import unittest


class NewsTimesTests(unittest.TestCase):
    def test_times(self):
        from news.times import _parse_date
        self.assertEqual(_parse_date("1970-01-01T09:00:00", "ko"), 0)
        self.assertEqual(_parse_date("1970-01-01T09:00:00Z", "ko"), 32400)
        self.assertEqual(_parse_date("Thu, 01 Jan 1970 09:00:00 +09:00", "en"), 0)
        self.assertIsNone(_parse_date("bad", "en"))


class NewsDeduplicateTests(unittest.TestCase):
    def test_deduplicate(self):
        from news.deduplicate import GN, NEWS_MAX_AGE, merge_stories
        direct = {"link": "direct", "id": 1, "ts": 900, "title": "ABC"}
        relay = dict(direct, link=GN + "/other", ts=990, id=2, title="ＡＢＣ!")
        stale = dict(direct, ts=900 - NEWS_MAX_AGE, title="old", id=3)
        self.assertEqual(merge_stories({"x": {"items": [relay, stale, direct]}}, 1000), [direct])
        with self.assertRaises(RuntimeError):
            merge_stories({}, 1000)


class NewsPollingTests(unittest.TestCase):
    def test_polling(self):
        from news import polling as p
        from unittest.mock import patch
        feeds = [("one", "a"), ("two", "b")]
        with patch.dict(p.FEED_STATE, clear=True), patch.object(p, "FEEDS", feeds), patch.object(p, "STAGGER_FEEDS", {"b"}), \
             patch.object(p, "wait"), patch.object(p.time, "time", return_value=100), patch.object(p.FEED_POOL, "submit") as submit:
            p.poll_feeds()
            p.poll_feeds()
            submit.assert_called_once_with(p._fetch_feed, feeds[0])
            self.assertEqual(p.FEED_STATE["a"]["next"], 160)
            self.assertGreater(p.FEED_STATE["b"]["next"], 100)


class NewsServiceTests(unittest.TestCase):
    def test_service(self):
        from news import service as s
        from unittest.mock import patch
        item = {"id": 1, "ts": 100, "title": "A", "link": "a", "lang": "en", "cat": "general"}
        with patch.dict(s.FEED_STATE, {"a": {"items": [item]}}, clear=True), patch.object(s, "poll_feeds", return_value=100), \
             patch.dict(s.NEWS_SCOPE), patch.dict(s.NEWS_ALL):
            self.assertEqual(s.load_news(), [item])
            self.assertEqual(s.NEWS_SCOPE["core"], {1})
            self.assertEqual(s.NEWS_ALL["items"], [item])


class NewsRoutesTests(unittest.TestCase):
    def test_routes(self):
        from news import routes as r, search, hold_state, visibility
        from unittest.mock import patch
        item = {"id": 1, "title": "Test", "lang": "en", "src": "news"}
        other = dict(item, id=2, title="Other")
        with patch.object(r.NEWS, "get", return_value=[item, other]), patch.dict(search.NEWS_SCOPE, core={1}), \
             patch.dict(search.NEWS_ALL, items=[item, other]), patch.object(search, "_tr_cache", return_value={"Other": "테스트"}), \
             patch.object(r, "settings", return_value={}), patch.object(r, "_tr_configured", return_value=[]) as engines, \
             patch.object(r, "translations_for", return_value={}), patch.dict(hold_state.TR_FIRST, clear=True), patch.dict(r.TR, busy=True), \
             patch.object(visibility.time, "time", return_value=1000) as clock:
            self.assertEqual(r.get_news()["items"], [item])
            self.assertEqual(r.get_news("all", "테스트")["items"], [other])
            engines.return_value = ["apps-script"]
            self.assertEqual(r.get_news()["items"], [])
            clock.return_value = 1000 + hold_state.TR_HOLD
            self.assertEqual(r.get_news()["items"], [item])


class NewsStatusTests(unittest.TestCase):
    def test_status(self):
        from news import status as s
        from unittest.mock import patch
        with patch.dict(s.FEED_STATE, {"a": {"items": [1], "error": None, "dropped": 3}, "b": {"items": [], "error": "HTTP 429"}}, clear=True), \
             patch.object(s.NEWS, "data", [{"wide": True}, {}]), patch.dict(s.NEWS_SCOPE, core={1}):
            data = s.feed_status()["피드"]
            self.assertEqual((data["with_items"], data["filtered_out"]), (1, 3))
            self.assertEqual(data["news_tab_only"], 1)
            self.assertEqual(data["market_tab"], 1)
            self.assertEqual(list(data["failing"].values()), ["HTTP 429"])


class NewsPrivacyTests(unittest.TestCase):
    def test_privacy(self):
        from news.status import failing_feeds
        from json import dumps
        base = "https" + "://feeds.example.test/"
        errors = failing_feeds({
            base + "private?filter=private": {"error": "ConnectionError: private"},
            base + "?id=private": {"error": "HTTP 403 (private)"},
            base + "ok": {"error": None},
            "//[bad/": {"error": "private"},
        })
        self.assertEqual(errors, {"feeds.example.test #1": "수집 실패", "feeds.example.test #2": "HTTP 403", "feed #4": "수집 실패"})
        self.assertNotIn("private", dumps(errors))
