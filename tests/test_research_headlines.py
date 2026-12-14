import unittest


class ResearchRssTests(unittest.TestCase):
    def test_rss(self):
        from research import rss
        from unittest.mock import patch
        link = "https" + "://example.test/a"
        with patch.object(rss.SESSION, "get") as get, patch.object(rss.time, "time", return_value=1767225600):
            get.return_value.content = ("<rss>" + "".join(
                f"<item><title>Headline - Source</title><source>Source</source><pubDate>2026-01-01T00:00:00Z</pubDate><link>{url}</link></item>"
                for url in [link, "missing"]) + "</rss>").encode()
            row, = rss._rss_items("example", None)
            self.assertEqual((row["title"], row["src"]), ("Headline", "Source"))


class ResearchKrNewsTests(unittest.TestCase):
    def test_kr_news(self):
        from research import kr_news as k
        from unittest.mock import patch
        entry = {"officeId": "000", "articleId": "12", "title": "A &amp; B", "datetime": "202601011200"}
        with patch.object(k.SESSION, "get") as get:
            get.return_value.json.return_value = [{"items": [entry, dict(entry, articleId="invalid"), dict(entry, datetime="")] }]
            row, = k.korean_news("111111.KS")
            self.assertEqual((row["title"], row["lang"]), ("A & B", "ko"))


class ResearchNewsTests(unittest.TestCase):
    def test_news(self):
        from research import news as n
        from unittest.mock import patch
        with patch.object(n, "_rss_items", return_value=[{"title": "Same", "ts": 10, "src": "Test"}]), \
             patch.object(n, "korean_news", return_value=["local"]):
            self.assertEqual(n.load_stock_news("111111.KS"), ["local"])
            self.assertEqual(len(n.load_stock_news("ABC")), 1)


class ResearchHeadlinesTests(unittest.TestCase):
    def test_headlines(self):
        from research import headlines as h
        from unittest.mock import patch
        items = [{"title": "title", "lang": "en"}, {"title": "제목", "lang": "ko"}]
        with patch.object(h, "stock_cached", return_value=items), patch.object(h, "settings", return_value={}), \
             patch.object(h, "_tr_configured", return_value=["apps-script"]), patch.object(h, "_tr_ready", return_value=[]), \
             patch.object(h, "translations_for", return_value={"title": "번역"}) as tr:
            data = h.get_stock_news("abc")
            self.assertEqual(data["items"][0]["ko"], "번역")
            self.assertNotIn("ko", items[0])
            tr.assert_called_once_with(["title"])
