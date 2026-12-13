import unittest


class NewsHeadlinesTests(unittest.TestCase):
    def test_headlines(self):
        from news.headlines import clean_title
        self.assertEqual(clean_title("<속보>  <b>A</b> &amp;amp;  B"), "<속보> A & B")
        self.assertEqual(clean_title(None), "")


class NewsScriptsTests(unittest.TestCase):
    def test_scripts(self):
        from news.scripts import foreign_script
        self.assertTrue(foreign_script("日本銀行"))
        self.assertFalse(foreign_script("日本銀行 발표"))
        self.assertFalse(foreign_script("Q3 results"))


class NewsTopicsTests(unittest.TestCase):
    def test_topics(self):
        from news.topics import _classify
        self.assertEqual(_classify("Bitcoin update", "market"), "crypto")
        self.assertEqual(_classify("Sample", "market"), "market")
        self.assertEqual(_classify("Sample", "general"), "general")


class NewsRelevanceTests(unittest.TestCase):
    def test_relevance(self):
        from news.relevance import hard_news
        self.assertTrue(hard_news("스포츠 기업 매출 발표"))
        self.assertTrue(hard_news("bitcoin"))
        self.assertFalse(hard_news("sample"))


class NewsNoticesTests(unittest.TestCase):
    def test_notices(self):
        from news.notices import _is_junk
        self.assertTrue(_is_junk("[부고] 성명", "/example", "ko"))
        self.assertTrue(_is_junk("日本銀行", "", "en"))
        self.assertFalse(_is_junk("日本銀行", "", "ja"))


class NewsSectionsTests(unittest.TestCase):
    def test_sections(self):
        from news.sections import _is_soft, _soft_section
        self.assertTrue(_soft_section("News/Entertainment"))
        self.assertTrue(_is_soft("결과", "", ["스포츠|일반"]))
        self.assertFalse(_is_soft("기업 매출 발표", "", ["스포츠"]))


class NewsKoreanTests(unittest.TestCase):
    def test_korean(self):
        from news.korean import _ko_default
        self.assertEqual(_ko_default("", ["경제/기업"], "general"), "market")
        self.assertEqual(_ko_default("", ["정치"], "general"), "politics")
        self.assertEqual(_ko_default("", ["정치"], "crypto"), "crypto")


class NewsCategoriesTests(unittest.TestCase):
    def test_categories(self):
        from news.categories import item_cat
        self.assertEqual(item_cat("[사진] 결과", "", ["스포츠"], "ko", "general"), (None, False))
        self.assertEqual(item_cat("Sample", "", [], "en", "general"), ("general", True))
        self.assertEqual(item_cat("Sample", "", [], "fr", "general"), ("general", False))


class NewsTimesTests(unittest.TestCase):
    def test_times(self):
        from news.times import _parse_date
        self.assertEqual(_parse_date("1970-01-01T09:00:00", "ko"), 0)
        self.assertEqual(_parse_date("1970-01-01T09:00:00Z", "ko"), 32400)
        self.assertEqual(_parse_date("Thu, 01 Jan 1970 09:00:00 +09:00", "en"), 0)
        self.assertIsNone(_parse_date("bad", "en"))


class NewsFlashTests(unittest.TestCase):
    def test_flash(self):
        from news.flash import is_flash
        self.assertTrue(is_flash({"lang": "ko", "title": "[긴급] 공지"}))
        self.assertTrue(is_flash({"lang": "ja", "title": "速報 sample"}))
        self.assertTrue(is_flash({"flash": 1}))
        self.assertFalse(is_flash({"lang": "en", "title": "ordinary update"}))


class NewsSourcesScheduleTests(unittest.TestCase):
    def test_schedule(self):
        from news.sources.schedule import FAST, NORMAL, SLOW
        self.assertEqual((FAST, NORMAL, SLOW), (30, 120, 300))


class NewsSourcesSearchTests(unittest.TestCase):
    def test_search(self):
        from news.sources.search import GN, GN_KO, gn_search
        from urllib.parse import parse_qs, urlparse
        url = gn_search("환율 시장", GN_KO)
        self.assertTrue(url.startswith(GN))
        params = parse_qs(urlparse(url).query)
        self.assertEqual(params["q"], ["환율 시장"])
        self.assertEqual(params["gl"], ["KR"])


class NewsSourcesExceptionsTests(unittest.TestCase):
    def test_exceptions(self):
        from news.sources import exceptions as e
        self.assertEqual(e.GN_RENAME["v.daum.net"], "다음뉴스")
        self.assertIn("MarketBeat", e.GN_BLOCK)
        self.assertIn(9 * 3600, e.FEED_CLOCK_FIX.values())
        self.assertTrue(e.NO_DATE_FEEDS)
        self.assertTrue(e.FLASH_FEEDS)
        self.assertTrue(e.MIXED_FEEDS)


class NewsCatalogTests(unittest.TestCase):
    def test_catalog(self):
        from news import catalog as c
        from unittest.mock import patch
        import main
        public = len(main.app.routes) == 81
        self.assertEqual(len(c.FEEDS), 1499 if public else 1500)
        self.assertEqual(c._LOCAL_POS, 454 + 814)
        self.assertFalse(public and any(r[0] == "964" for r in c.FEEDS))
        self.assertTrue(c.STAGGER_FEEDS <= {row[1] for row in c.FEEDS})
        with patch.object(c, "FEEDS", list(c.FEEDS)), patch.object(c, "WIDE_FEEDS", set(c.WIDE_FEEDS)):
            entry = ("example", "feed", "en", "general", 600)
            count = len(c.FEEDS)
            c.include_local_sources([entry, entry])
            self.assertEqual(len(c.FEEDS), count + 1)
            self.assertEqual(c.FEEDS[c._LOCAL_POS], entry)
            self.assertIn("feed", c.WIDE_FEEDS)


class NewsFeedTests(unittest.TestCase):
    def test_feed(self):
        from news import feed as f
        from unittest.mock import patch
        entry = ("sample", "feed", "en", "general", 60)
        state = {"items": ["old"], "error": "previous", "cond": {}, "blocked": 1}
        with patch.dict(f.FEED_STATE, {"feed": state}, clear=True), patch.object(f.SESSION, "get") as send, \
             patch.object(f.time, "time", return_value=1000):
            response = send.return_value
            response.headers = {"Retry-After": "7200"}
            for code, wait in [(304, 60), (401, 1800), (403, 3600), (429, 3600)]:
                response.status_code = code
                f._fetch_feed(entry)
                self.assertEqual(state["next"], 1000 + wait)
                self.assertEqual(state["items"], ["old"])
                if code == 304:
                    self.assertIsNone(state["error"])
                    self.assertEqual(state["blocked"], 0)


class NewsXmlEntriesTests(unittest.TestCase):
    def test_xml_entries(self):
        from news.xml_entries import xml_entries
        from xml.etree import ElementTree as ET
        root = ET.fromstring("""<r xmlns:n="news"><item><link>X</link><category>stock</category></item>
            <entry><link href="Y"/><category term="atom"/></entry>
            <url><loc>skip</loc></url><url><loc>Z</loc><n:news><n:publication_date>d</n:publication_date></n:news></url></r>""")
        rows = list(xml_entries(root))
        self.assertEqual([r["link"] for r, _ in rows], ["X", "Y", "Z"])
        self.assertEqual(rows[1][1], ["atom"])
        self.assertEqual(rows[2][0]["pubDate"], "d")


class NewsParseTests(unittest.TestCase):
    def test_parse(self):
        from news.parse import parse_entries
        from xml.etree import ElementTree as ET
        link = "https" + "://sample.org/"
        root = ET.fromstring("<rss>" + "".join(
            f"<item><title>경제 - v.daum.net</title><link>{link}{i}</link><source>v.daum.net</source><pubDate>{day}</pubDate></item>"
            for i, day in enumerate(["2026-01-01T00:00:00Z", "2030-01-01T00:00:00Z", ""])) + "</rss>")
        items, _, _ = parse_entries(root, (None, "sample", "en", "general", 60), {}, 1767225600)
        item, = items
        self.assertEqual((item["lang"], item["title"], item["src"]), ("ko", "경제", "다음뉴스"))


class NewsResponseTests(unittest.TestCase):
    def test_response(self):
        from news.response import defer_response
        from unittest.mock import Mock
        state = {"blocked": 20}
        self.assertTrue(defer_response(Mock(status_code=404), state, 0, 60))
        self.assertEqual(state["next"], 21600)
        self.assertTrue(defer_response(Mock(status_code=429, headers={}), state, 0, 60))
        self.assertEqual(state["next"], 900)
        self.assertFalse(defer_response(Mock(status_code=200), state, 0, 60))


class NewsDeduplicateTests(unittest.TestCase):
    def test_deduplicate(self):
        from news.deduplicate import GN, NEWS_MAX_AGE, merge_stories
        direct = {"link": "direct", "id": 1, "ts": 900, "title": "ABC"}
        relay = dict(direct, link=GN + "/other", ts=990, id=2, title="ＡＢＣ!")
        stale = dict(direct, ts=900 - NEWS_MAX_AGE, title="old", id=3)
        self.assertEqual(merge_stories({"x": {"items": [relay, stale, direct]}}, 1000), [direct])
        with self.assertRaises(RuntimeError):
            merge_stories({}, 1000)


class NewsSelectionTests(unittest.TestCase):
    def test_selection(self):
        from news.selection import visible_ids
        items = [{"id": i, "ts": 10000 - i, "title": "sample", "lang": "en", "cat": "market"} for i in range(3003)]
        items[0]["wide"] = 1
        items[3002]["flash"] = 1
        core, wide = visible_ids(items, 10000)
        self.assertNotIn(0, core)
        self.assertIn(0, wide)
        self.assertNotIn(3001, wide)
        self.assertTrue(3002 in core and 3002 in wide)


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


class NewsAttributionTests(unittest.TestCase):
    def test_attribution(self):
        from news import attribution as m
        from unittest.mock import patch
        url="https"+"://sample.org/feed"
        row={"source":"daily","title":"한글 뉴스 - daily","link":"null/article?a=1&amp;b=2"}
        with patch.object(m,"GN_RENAME",{"daily":"sample"}),patch.object(m,"GN_BLOCK",{"skip"}):
            self.assertEqual(m.attribution(row,None,url,"en"),("한글 뉴스","https"+"://sample.org/article?a=1&b=2","sample","ko"))
            self.assertIsNone(m.attribution(dict(row,source="skip"),None,url,"en"))
            self.assertEqual(m.attribution(dict(row,title="Press: Example"),"Press",url,"en")[0],"Example")


class NewsPublicationTests(unittest.TestCase):
    def test_publication(self):
        from news import publication as m
        from unittest.mock import patch
        link="https"+"://sample.org/article"
        seen={}
        with patch.object(m,"NO_DATE_FEEDS",{"sample"}),patch.object(m,"FEED_CLOCK_FIX",{}):
            def check(row,known):
                return m.published_at(row,"sample","en","Title",link,1735690000,known,seen)
            self.assertIsNone(check({},None))
            self.assertEqual(seen[link],0)
            self.assertEqual(check({},{}),1735690000)
            self.assertEqual(check({},{link:1735689800}),1735689800)
            self.assertEqual(check({"date":"2025-01-01"},{}),1735690000)
            self.assertEqual(check({"date":"2025-01-01T00:16:40Z"},{}),1735690600)
            self.assertIsNone(check({"date":"2025-01-01T00:16:41Z"},{}))
            self.assertIsNone(check({"date":"bad"},{}))


class NewsPlacementTests(unittest.TestCase):
    def test_placement(self):
        from news import placement as m
        from unittest.mock import patch
        args=("sample","link",[],"en")
        with patch.object(m,"MIXED_FEEDS",{"source"}),patch.object(m,"WIDE_FEEDS",{"source"}),patch.object(m,"item_cat",return_value=("general",True)) as classify:
            self.assertEqual(m.place_article(*args,"market","source"),("general",False))
            self.assertEqual(classify.call_args.args[-1],"general")
            self.assertEqual(m.place_article(*args,"market","normal"),("general",True))
            self.assertEqual(classify.call_args.args[-1],"market")
        with patch.object(m,"_is_junk",return_value=True):
            self.assertEqual(m.place_article(*args,"soft","normal"),(None,False))


class NewsRecordTests(unittest.TestCase):
    def test_record(self):
        from news import record as m
        from unittest.mock import patch
        with patch.object(m,"FLASH_FEEDS",{"source"}):
            args=("Title","link","Name","en","general",120,100)
            one=m.article_record(*args,True,"source")
            two=m.article_record(*args,False,"source")
            self.assertEqual(one["id"],two["id"])
            self.assertEqual(one["ts"],100)
            self.assertEqual(one["flash"],1)
            self.assertEqual(two["wide"],1)
            self.assertNotIn("flash",two)


class NewsSearchTests(unittest.TestCase):
    def test_search(self):
        from news import search as m
        from unittest.mock import patch
        a={"id":1,"title":"A","src":"first","lang":"en"}
        b=dict(a,id=2,title="B",src="second")
        with patch.dict(m.NEWS_SCOPE,core={1}),patch.dict(m.NEWS_ALL,items=[b]*16000),patch.object(m,"_tr_cache",return_value={"B":"이름"}) as ko:
            self.assertEqual(m.select_items([a,b],"market","",0),[a])
            self.assertEqual(m.select_items([a],"all","",3000),[a])
            self.assertEqual(len(m.select_items([a],"all","",20000)),15000)
            ko.assert_not_called()
            self.assertEqual(m.select_items([a],"all","이름",2),[b,b])
            self.assertEqual(m.select_items([a],"all","SECOND",1),[b])


class NewsHoldStateTests(unittest.TestCase):
    def test_hold_state(self):
        from news import hold_state as m
        from unittest.mock import patch
        self.assertEqual(m.TR_HOLD,20)
        with patch.dict(m.TR_FIRST,clear=True):
            m.TR_FIRST["sample"]=7
            from news.hold_state import TR_FIRST
            self.assertEqual(TR_FIRST["sample"],7)


class NewsVisibilityTests(unittest.TestCase):
    def test_visibility(self):
        from news import visibility as m
        from unittest.mock import patch
        source={"title":"X","lang":"en"}
        korean={"title":"가","lang":"ko"}
        with patch.dict(m.TR_FIRST,clear=True),patch.object(m.time,"time",return_value=100) as now:
            self.assertEqual(m.visible_headlines([korean,source],{},True),([korean],{"X"}))
            now.return_value+=m.TR_HOLD
            self.assertEqual(m.visible_headlines([source],{},True),([source],{"X"}))
            self.assertEqual(m.TR_FIRST["X"],0)
            self.assertEqual(m.visible_headlines([source],{"X":"다"},True),([dict(source,ko="다")],set()))
            self.assertFalse(m.TR_FIRST)
            self.assertEqual(m.visible_headlines([source],{},False),([source],{"X"}))


class NewsConcurrentCleanupTests(unittest.TestCase):
    def test_concurrent_cleanup(self):
        from news import visibility as m
        from unittest.mock import patch
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        gate=Barrier(2)
        class Shared(dict):
            def snapshot(self):
                values=dict(self.items())
                gate.wait(5)
                return values
            def __iter__(self):
                return iter(self.snapshot())
            def copy(self):
                return self.snapshot()
        entries=Shared(stale=10)
        with patch.object(m,"TR_FIRST",entries), ThreadPoolExecutor(max_workers=2) as pool:
            futures=[pool.submit(m.visible_headlines,[],{},True) for _ in range(2)]
            for future in futures:
                self.assertEqual(future.result(timeout=10),([],set()))
        self.assertFalse(entries)
