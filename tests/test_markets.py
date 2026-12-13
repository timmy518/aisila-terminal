import unittest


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


class MarketsUniverseTests(unittest.TestCase):
    def test_universe(self):
        from markets.universe import MARKETS, ALL_SYMBOLS
        self.assertEqual(ALL_SYMBOLS, [s for _, rows in MARKETS for s, _, _ in rows])
        self.assertEqual(len(set(ALL_SYMBOLS)), len(ALL_SYMBOLS))
        self.assertIn("^GSPC", ALL_SYMBOLS)
        self.assertIn("KRW=X", ALL_SYMBOLS)


class MarketsQuotesTests(unittest.TestCase):
    def test_quotes(self):
        from markets import quotes
        from unittest.mock import patch
        prices = {"A": {"fulldayPrice": 3, "close": [1, None, 2], "chartPreviousClose": 1},
                  "B": {"close": [None]}}
        with patch.object(quotes, "yahoo_spark", return_value=prices) as fetcher:
            rows = quotes.load_quotes()
            self.assertEqual(rows["A"], {"price": 3, "prev": 1, "spark": [1, 2]})
            self.assertIsNone(rows["B"]["price"])
            for loader in (quotes.load_daily, quotes.load_weekly):
                self.assertEqual(loader()["A"], [1, 2])
            self.assertEqual([c.args[1:] for c in fetcher.call_args_list], [("1d", "5m"), ("3mo", "1d"), ("1y", "1wk")])


class MarketsSectorsTests(unittest.TestCase):
    def test_sectors(self):
        from markets import sectors
        from unittest.mock import patch
        with patch.object(sectors, "yahoo_spark", return_value={"XLK": {"close": [100, None, 115]}}) as quotes:
            row, = sectors.load_sectors()
            self.assertEqual((row["d1"], row["d5"], row["d20"]), (15, None, None))
            quotes.return_value = {}
            with self.assertRaises(RuntimeError):
                sectors.load_sectors()


class MarketsWorkbookTests(unittest.TestCase):
    def test_workbook(self):
        from markets.workbook import _xlsx_rows
        import io, zipfile
        stream = io.BytesIO()
        ns = 'xmlns="http' + '://schemas.openxmlformats.org/spreadsheetml/2006/main"'
        with zipfile.ZipFile(stream, "w") as book:
            book.writestr("xl/sharedStrings.xml", f'<sst {ns}><si><r><t>A</t></r><r><t>B</t></r></si></sst>')
            book.writestr("xl/worksheets/sheet1.xml", f'<sheet {ns}><row><c r="B1" t="s"><v>0</v></c><c r="AA1"><v>4</v></c></row></sheet>')
        self.assertEqual(_xlsx_rows(stream.getvalue()), [["", "AB"] + [""] * 24 + ["4"]])


class MarketsTickersTests(unittest.TestCase):
    def test_tickers(self):
        from markets.tickers import ticker_key
        self.assertEqual({ticker_key(s) for s in ("brk.b", "BRK/B", "BRK-B", "BRKB")}, {"BRKB"})
        self.assertEqual(ticker_key("005930.KS"), "005930KS")


class MarketsConstituentsTests(unittest.TestCase):
    def test_constituents(self):
        from markets import constituents as c
        from unittest.mock import patch
        with patch.object(c.SESSION, "get") as get, patch.object(c, "_xlsx_rows", return_value=[["Ticker", "Weight"]]):
            get.return_value.text = '<table id="constituents"><tr></tr></table>'
            with self.assertRaisesRegex(RuntimeError, "0개"):
                c.load_constituents()
            self.assertEqual(get.call_count, 2 if hasattr(c, "SP500_WIKI") else 1)
            self.assertEqual(get.call_args_list[0].args[0], c.SPY_HOLDINGS)
        tickers = [chr(65 + i // 26) + chr(65 + i % 26) for i in range(400)]
        sectors = [["Ticker", "Weight", "Name", "Sector"]] + [[sym, "0.25", sym, "Financials"] for sym in tickers]
        with patch.object(c.SESSION, "get") as get, patch.object(c, "_xlsx_rows", return_value=sectors):
            body = "".join(f"<tr><td>{s}</td><td>{s}</td><td>Financials</td><td>Bank</td></tr>" for s in tickers)
            get.return_value.text = '<table id="constituents"><tr></tr>' + body + '</table>'
            rows = c.load_constituents()
            self.assertEqual([r["sym"] for r in rows], tickers)
            self.assertEqual(rows[0]["sector"], "금융")
            self.assertEqual(sum(r["w"] for r in rows), 100)


class MarketsRefreshTests(unittest.TestCase):
    def test_refresh(self):
        from markets import refresh
        from datetime import datetime, timezone
        from unittest.mock import patch
        with patch.object(refresh, "datetime") as clock:
            for day, expected in [(2, 120), (3, 1800)]:
                clock.now.return_value = datetime(2026, 1, day, 15, tzinfo=timezone.utc)
                self.assertEqual(refresh.map_ttl(), expected)


class MarketsHeatmapTests(unittest.TestCase):
    def test_heatmap(self):
        from markets import heatmap as m
        from unittest.mock import patch
        stocks = [{"sym": str(i)} for i in range(300)]
        prices = {s["sym"]: {"close": [10, 11]} for s in stocks}
        with patch.object(m.CONSTITUENTS, "get", return_value=stocks), patch.object(m, "yahoo_spark", return_value=prices):
            rows = m.load_map()
            self.assertEqual(len(rows), 300)
            self.assertEqual(rows[-1]["d1"], 10)
            prices.pop("17")
            with self.assertRaisesRegex(RuntimeError, "299"):
                m.load_map()


class MarketsNamesTests(unittest.TestCase):
    def test_names(self):
        from markets import names
        from unittest.mock import patch
        rows = [{"sym": "BRK-B", "name": "B"}, {"sym": "ZZ"}]
        with patch.object(names.NAMES, "get", return_value={"BRKB": "비"}):
            self.assertEqual(names.with_korean(rows), [dict(rows[0], ko="비"), dict(rows[1], ko="")])
        self.assertNotIn("ko", rows[0])


class MarketsTapeSymbolsTests(unittest.TestCase):
    def test_tape_symbols(self):
        from markets.tape_symbols import TAPE_STOCKS, TAPE_STOCKS_KR
        self.assertEqual(len({s[:6] for s in TAPE_STOCKS_KR}), 40)
        self.assertTrue(all(s[:6].isdigit() for s in TAPE_STOCKS_KR))
        self.assertIn("AAPL", TAPE_STOCKS)
        self.assertTrue(all(TAPE_STOCKS.values()))


class MarketsTapeGoogleTests(unittest.TestCase):
    def test_tape_google(self):
        from markets import tape_google as provider
        from unittest.mock import patch
        import json
        with patch.object(provider.SESSION, "post") as post:
            post.return_value.text = json.dumps([[None, None, json.dumps([[]])]])
            try:
                rows = provider._tape_google()
            except RuntimeError as error:
                self.assertIn("부족", str(error))
                post.assert_called_once()
            else:
                self.assertEqual(rows, [])
                post.assert_not_called()


class MarketsTapeYahooTests(unittest.TestCase):
    def test_tape_yahoo(self):
        from markets import tape_yahoo as provider
        from unittest.mock import patch
        data = {"AAA": {"close": [4, None], "chartPreviousClose": 3}, "BBB": {}}
        with patch.object(provider, "yahoo_spark", return_value=data):
            self.assertEqual(provider._tape_yahoo(), [{"sym": "AAA", "price": 4, "prev": 3, "ext": None}])


class MarketsTapeUsTests(unittest.TestCase):
    def test_tape_us(self):
        from markets import tape_us as tape
        from unittest.mock import patch
        live = "google_retry_at" in tape.TAPE_STATE
        with patch.dict(tape.TAPE_STATE), patch.object(tape, "_tape_google", side_effect=ValueError("test")) as first, \
             patch.object(tape, "_tape_yahoo", return_value=[{}]), patch("builtins.print"):
            for _ in range(2):
                self.assertEqual(tape.load_tape()["source"], "yahoo")
            self.assertEqual(first.call_count, int(live))
            self.assertEqual(tape.TAPE.ttl(), 15)


class MarketsTapeKrTests(unittest.TestCase):
    def test_tape_kr(self):
        from markets import tape_kr as tape
        from unittest.mock import patch
        symbol = next(iter(tape.TAPE_STOCKS_KR))
        data = [{"itemCode": symbol[:6], "closePriceRaw": "83", "compareToPreviousClosePriceRaw": "-4", "localTradedAt": "2000-01-03"}, {"itemCode": "other", "closePriceRaw": 2}]
        with patch.object(tape.SESSION, "get") as get:
            get.return_value.json.return_value = {"datas": data}
            ret = tape.load_tape_kr()
            self.assertFalse(ret["open_today"])
            self.assertEqual(ret["rows"], [{"sym": symbol, "price": 83, "prev": 87}])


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


class MarketsInstrumentsTests(unittest.TestCase):
    def test_instruments(self):
        from markets.instruments import RE_KR_TICKER, RE_US_TICKER
        self.assertTrue(RE_US_TICKER.fullmatch("BRK-B"))
        self.assertIsNone(RE_US_TICKER.fullmatch("BRK.B"))
        self.assertTrue(RE_KR_TICKER.fullmatch("005930.KS"))
        self.assertIsNone(RE_KR_TICKER.fullmatch("12345.KQ"))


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
        if len(main.app.routes) == 81:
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
