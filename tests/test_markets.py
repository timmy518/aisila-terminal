import unittest

from edition import PUBLIC


class MarketsHttpTests(unittest.TestCase):
    def test_http(self):
        from markets.http import HEADERS, SESSION
        self.assertEqual(SESSION.headers["Accept"], HEADERS["Accept"])
        self.assertEqual(next(iter(SESSION.adapters.values())).max_retries.total, 1)


class MarketsSettingsTests(unittest.TestCase):
    def test_settings(self):
        from pathlib import Path
        import tempfile
        from unittest.mock import patch
        from markets import settings
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "test.json"
            with patch.object(settings, "SETTINGS_FILE", path):
                self.assertEqual(settings.settings(), {})
                self.assertEqual(settings.settings(), settings.SETTINGS_TEMPLATE)
                path.write_text("{}", encoding="utf-8")
                self.assertEqual(settings.settings(), {})


class MarketsCacheTests(unittest.TestCase):
    def test_cache(self):
        from unittest.mock import Mock
        from markets.cache import Cache
        load = Mock(side_effect=[42, ValueError("offline")])
        cache = Cache("test", load, 60)
        self.assertEqual([cache.get(), cache.get()], [42, 42])
        load.assert_called_once_with()
        cache.ts = 0
        self.assertEqual(cache.get(), 42)
        self.assertEqual(load.call_count, 2)
        self.assertIsNotNone(cache.stale())


class MarketsHoursTests(unittest.TestCase):
    def test_hours(self):
        from datetime import datetime, timezone
        from unittest.mock import patch
        from markets import hours
        with patch.object(hours, "datetime") as clock:
            clock.now.return_value = datetime(2026, 12, 6, 23, tzinfo=timezone.utc)
            self.assertTrue(hours._kr_hours())
            self.assertFalse(hours._us_hours())
            clock.now.return_value = datetime(2026, 12, 7, 13, 30, tzinfo=timezone.utc)
            self.assertTrue(hours._us_regular())
            self.assertFalse(hours._kr_hours())


class MarketsSparkTests(unittest.TestCase):
    def test_spark(self):
        from markets import spark
        from unittest.mock import patch, Mock
        from urllib.parse import urlparse, parse_qs
        chunks = []
        def respond(address, timeout):
            parts = parse_qs(urlparse(address).query)
            keys = parts["symbols"][0].split(",")
            chunks.append(len(keys))
            mock = Mock()
            mock.json.return_value = dict.fromkeys(keys, True)
            return mock
        symbols = [f"SYM{i}" for i in range(41)]
        with patch.object(spark.SESSION, "get", side_effect=respond):
            self.assertEqual(set(spark.yahoo_spark(symbols, "1d", "5m")), set(symbols))
        self.assertEqual(sorted(chunks), [1, 20, 20])


class MarketsSeriesTests(unittest.TestCase):
    def test_series(self):
        from markets.series import _closes, _thin
        self.assertEqual(_closes({"close": [None, 0, 5]}), [0, 5])
        self.assertEqual(_closes({}), [])
        self.assertEqual(_thin(list(range(10)), 3), [0, 3, 6, 9])
        self.assertEqual(_thin([1, 2], 2), [1, 2])


class MarketsNamesTests(unittest.TestCase):
    def test_names(self):
        from markets import names
        from unittest.mock import patch
        rows = [{"sym": "BRK-B", "name": "B"}, {"sym": "ZZ"}]
        with patch.object(names.NAMES, "get", return_value={"BRKB": "비"}):
            self.assertEqual(names.with_korean(rows), [dict(rows[0], ko="비"), dict(rows[1], ko="")])
        self.assertNotIn("ko", rows[0])


class MarketsRoutesTests(unittest.TestCase):
    def test_routes(self):
        from markets import routes
        from unittest.mock import patch
        sym = routes.MARKETS[0][1][0][0]
        with patch.object(routes.QUOTES, "get", return_value={sym: {"price": 2, "prev": 1, "spark": [2]}}), \
             patch.object(routes.SERIES["1d"], "get", return_value={sym: [1, 2]}):
            self.assertEqual(routes.get_quotes("1d")["groups"][0]["rows"][0]["spark"], [1, 2])
            self.assertEqual(routes.get_quotes()["groups"][0]["rows"][0]["spark"], [2])
        with patch.object(routes.TAPE_KR, "get", return_value=None):
            self.assertIsNone(routes.get_tape("kr")["open_today"])


class MarketsCacheStatusTests(unittest.TestCase):
    def test_cache_status(self):
        from markets import cache_status as c
        from types import SimpleNamespace
        from unittest.mock import patch
        item = SimpleNamespace(name="test", ts=890, saved=910, error=None, ttl=lambda: 60)
        with patch.object(c, "QUOTES", item):
            self.assertEqual(c.cache_status(1000)["test"], {"age_sec": 110, "ttl_sec": 60, "saved_age_sec": 90, "error": None})
            item.ts = item.saved = 0
            self.assertEqual(c.cache_status(1000)["test"], {"age_sec": None, "ttl_sec": 60, "error": None})


class MarketsStatusTests(unittest.TestCase):
    def test_status(self):
        from fastapi.testclient import TestClient
        import auth
        import main
        client = TestClient(main.app)
        self.addCleanup(client.close)
        result = client.get("/api/mkt/status", headers={"X-Api-Token": auth._api_token()})
        self.assertEqual(result.status_code, 200)
        data = result.json()
        self.assertTrue({"보안볼트", "달력", "번역", "피드", "실시간시세", "점수기록", "뉴스백업", "TipRanks", "SEC"} <= data.keys())
        if PUBLIC:
            self.assertEqual(data["뉴스백업"], "게시본에서 원문 수집 중지")
        else:
            self.assertIsInstance(data["뉴스백업"], dict)


class MarketsRouterTests(unittest.TestCase):
    def test_router(self):
        from market import router
        from collections import Counter
        paths = Counter(r.path for r in router.routes)
        self.assertTrue(all(path.startswith("/api/mkt/") for path in paths))
        for endpoint in ("news", "news/social", "status", "stock/{sym}/options", "trades", "candles", "search"):
            self.assertEqual(paths["/api/mkt/" + endpoint], 1)


class MarketsSearchTermsTests(unittest.TestCase):
    def test_search_terms(self):
        from markets.search_terms import search_terms
        self.assertEqual(search_terms("a| Xy | 한국 |ab|| AB ",3),["xy","한국","ab"])
        self.assertEqual(search_terms(" | a",30),[])
        for limit in (10,30):
            self.assertEqual(len(search_terms("말씀|"*40,limit)),limit)


class LocalizedMarketsTests(unittest.TestCase):
    def test_market_pages_and_minimum_after_deduplication(self):
        from unittest.mock import Mock, patch
        from markets import names

        def page(url, timeout):
            exchange = url.split("/exchange/")[1].split("/")[0]
            number = int(url.split("?page=")[1].split("&")[0])
            offset = {"NASDAQ": 0, "NYSE": 10, "AMEX": 20}[exchange] + number - 1
            rows = [{"symbolCode": f"X{i}", "stockName": f"종목{i}"}
                    for i in range(22 * offset, min(499, 22 * offset + 22))]
            rows.extend([{"symbolCode": "BRK.B", "stockName": "한글"},
                         {"symbolCode": "brk-b", "stockName": "버크셔"}, {}])
            result = Mock()
            result.json.return_value = {"stocks": rows}
            return result

        with patch.object(names.SESSION, "get", side_effect=page) as fetch:
            labels = names.load_names()
        self.assertEqual(fetch.call_count, 23)
        self.assertEqual(len(labels), 500)
        self.assertEqual(labels["X498"], "종목498")
        self.assertEqual(labels["BRKB"], "버크셔")

        empty = Mock()
        empty.json.return_value = {}
        with patch.object(names.SESSION, "get", return_value=empty):
            with self.assertRaisesRegex(RuntimeError, "0개"):
                names.load_names()

    def test_market_map_and_sectors(self):
        from unittest.mock import Mock, patch
        from markets import names, routes
        data = [{"sym": "BRK/B", "name": "Original"}, {"sym": "Z"}]
        view = Mock(ts=123)
        view.get.return_value = data
        with patch.object(routes, "MAP", view), patch.object(names.NAMES, "get", return_value={"BRKB": "버크셔"}):
            self.assertEqual(routes.get_map(), {"ts": 123, "rows": [
                {"sym": "BRK/B", "name": "Original", "ko": "버크셔"}, {"sym": "Z", "ko": ""}]})
        self.assertNotIn("ko", data[0])
        with patch.object(routes, "SECTOR", view):
            self.assertEqual(routes.get_sectors(), {"ts": 123, "rows": data})
            view.get.return_value = None
            self.assertEqual(routes.get_sectors(), {"ts": 123, "rows": []})
