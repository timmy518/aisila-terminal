import unittest


class MonitoringTopicsLocalTests(unittest.TestCase):
    def test_local(self):
        from monitoring.topics.local import news_items
        from news.service import NEWS
        from unittest.mock import patch
        with patch.object(NEWS, "get", side_effect=[[1], None, RuntimeError()]):
            self.assertEqual([news_items(), news_items(), news_items()], [[1], [], []])


class MonitoringTopicsMapTests(unittest.TestCase):
    def test_map(self):
        from monitoring.topics import map as m
        from unittest.mock import patch
        stories = [{"title": "Test", "src": "Source", "lang": "en", "ts": 7.8}]
        with patch.object(m, "gazetteer", return_value={}), patch.object(m, "news_items", return_value=stories), \
             patch.object(m, "locate", return_value=[(1, 2, "City")]), patch.object(m, "cached", side_effect=lambda k, t, fn: fn()):
            self.assertEqual(m.live_news({})["rows"], [[1, 2, "Test", "", 7, "", "City", "Source", "en"]])


class MonitoringTopicsTrendsTests(unittest.TestCase):
    def test_trends(self):
        from monitoring.topics import trends as t
        from unittest.mock import patch
        with patch.object(t, "cached", side_effect=lambda k, ttl, fn: fn()), patch.object(t, "fetch") as read:
            read.return_value.text = "<item><title><![CDATA[A &amp;amp; B]]></title><ht:approx_traffic>5</ht:approx_traffic></item>" * 21
            rows = t.trends("XX")
            self.assertEqual((len(rows), rows[0]["term"], rows[0]["traffic"]), (20, "A & B", "5"))


class MonitoringTopicsTrendMapTests(unittest.TestCase):
    def test_trend_map(self):
        from monitoring.topics import trend_map as t
        from unittest.mock import patch
        geo = {"rows": [["XX", "", "Test", "", 1, 2]]}
        with patch.object(t, "TREND_GEOS", ["XX"]), patch.object(t, "TRENDS", {"thread": None}), \
             patch.object(t, "MEM", {"trends:XX": (1000, [{"term": "A"}, {"term": "B"}])}), \
             patch.object(t, "read_set", return_value=geo), patch.object(t.time, "time", return_value=2000) as now, \
             patch.object(t.threading, "Thread") as thread:
            row, = t.live_trends({})["rows"]
            self.assertEqual(row[:6], [1, 2, "A", "Test", "XX", "B"])
            thread.assert_not_called()
            now.return_value = 3000
            for _ in range(2):
                self.assertTrue(t.live_trends({})["loading"])
            thread.return_value.start.assert_called_once()


class MonitoringTopicsWikiTests(unittest.TestCase):
    def test_wiki(self):
        from monitoring.topics import wiki as w
        from unittest.mock import patch
        with patch.object(w, "cached", side_effect=lambda k, ttl, fn: fn()), patch.object(w, "fetch") as read:
            read.return_value.json.return_value = {"items": [{"articles": [{"article": a} for a in ["Main_Page", "File:demo", "Example_One"]]}]}
            self.assertEqual(w.wiki_top("XX"), [{"title": "Example One", "project": "", "views": 0}])


class MonitoringTopicsSocialTests(unittest.TestCase):
    def test_social(self):
        from monitoring.topics import social as s
        from unittest.mock import patch, Mock
        post = Mock()
        post.json.return_value = [{"name": "example", "history": [{"uses": n} for n in (2, 3, 4)]}]
        with patch.object(s, "cached", side_effect=lambda k, ttl, fn: fn()), patch.object(s, "fetch", side_effect=[ValueError(), post]):
            out = s.live_social({})
            self.assertFalse(out["bluesky"])
            self.assertEqual(out["mastodon"][0]["uses"], 5)


class MonitoringTopicsSearchTests(unittest.TestCase):
    def test_search(self):
        from monitoring.topics import search as s
        from unittest.mock import patch
        with patch.object(s, "fetch") as send:
            send.return_value.text = ("<item><title>First - A+B</title><source>A+B</source></item>"
                "<item><title>A &amp; B</title><pubDate>Thu, 01 Jan 2026 00:00:00 GMT</pubDate></item>")
            rows = s.google_news("sample", "hl=en")
            self.assertEqual([item["title"] for item in rows], ["A & B", "First"])


class MonitoringTopicsPersonTests(unittest.TestCase):
    def test_person(self):
        from monitoring.topics import person as p
        from fastapi import HTTPException
        from unittest.mock import patch
        with patch.object(p, "news_items", return_value=[{"title": "Test", "ts": 5}, {"title": "기타"}]), \
             patch.object(p, "google_news", side_effect=[RuntimeError(), ["world"]]), patch.object(p, "cached", side_effect=lambda k, ttl, fn: fn()):
            with self.assertRaises(HTTPException):
                p.live_person({})
            result = p.live_person({"name": "예시", "en": "Test"})
            self.assertEqual((result["home"], result["world"]), ([], ["world"]))
            self.assertEqual([row["title"] for row in result["mine"]], ["Test"])


class MonitoringTopicsArticleTitlesTests(unittest.TestCase):
    def test_article_titles(self):
        from monitoring.topics.article_titles import _slug
        base = "https" + "://example.test/"
        self.assertEqual(_slug(base + "1234"), "example.test")
        self.assertEqual(_slug(base + "a-long-example-article.html"), "A long example article")


class MonitoringTopicsArchivesTests(unittest.TestCase):
    def test_archives(self):
        from monitoring.topics import archives as a
        from unittest.mock import patch
        import zipfile
        from io import BytesIO
        file = BytesIO()
        with zipfile.ZipFile(file, "w") as archive:
            archive.writestr("example.tsv", b"empty\trow\n")
        with patch.object(a, "fetch") as read, patch.dict(a.GD, events={}):
            read.return_value.content = file.getvalue()
            a._gd_file("example")
            self.assertEqual(a.GD["events"], {})


class MonitoringTopicsUpdatesTests(unittest.TestCase):
    def test_updates(self):
        from monitoring.topics import updates as u
        from unittest.mock import patch
        with patch.dict(u.GD, events={}, files=set(), thread=1, seen=0), patch.object(u.time, "time", return_value=10000), \
             patch.object(u.threading, "Thread") as worker:
            u._gd_run()
            self.assertIsNone(u.GD["thread"])
            self.assertEqual(u.live_conflict({})["rows"], [])
            self.assertTrue(u.live_conflict({})["loading"])
            worker.return_value.start.assert_called_once()


class MonitoringTopicsOptionalTests(unittest.TestCase):
    def test_optional(self):
        from monitoring.topics import optional as o
        from unittest.mock import patch
        with patch.object(o, "conf", return_value=None), patch.object(o, "fetch") as send:
            self.assertEqual(o.live_ucdp({})["rows"], [])
            send.assert_not_called()


class TopicRefreshTests(unittest.TestCase):
    def test_continue_and_reset(self):
        from unittest.mock import call, patch
        from monitoring.topics import trend_map as m
        with patch.object(m, "TREND_GEOS", ["AA", "BB"]), patch.dict(m.TRENDS, thread=object()), \
                patch.object(m, "trends", side_effect=[TimeoutError, []]) as read, patch.object(m, "time") as clock:
            m._trends_fill()
            self.assertEqual(read.call_args_list, [call("AA"), call("BB")])
            self.assertIsNone(m.TRENDS["thread"])
            self.assertEqual(clock.sleep.call_count, 2)

    def test_optional_statistic_shape(self):
        from unittest.mock import Mock, patch
        from monitoring.topics import optional
        result = Mock()
        result.json.return_value = {"Result": [{}, {"latitude": 0, "longitude": 0, "source_article": "x" * 201}]}
        with patch.object(optional, "conf", return_value="fixture"), \
                patch.object(optional, "cached", side_effect=lambda key, ttl, fn: fn()), \
                patch.object(optional, "fetch", return_value=result):
            output = optional.live_ucdp({})
        self.assertEqual(len(output["rows"]), 1)
        self.assertEqual(len(output["rows"][0]), len(output["cols"]))
        self.assertEqual(len(output["rows"][0][5]), 200)
