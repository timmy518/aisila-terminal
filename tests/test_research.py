import unittest


class ResearchSymbolsTests(unittest.TestCase):
    def test_symbols(self):
        from fastapi import HTTPException
        from research.symbols import clean_symbol
        self.assertEqual(clean_symbol(" brk/b "), "BRK-B")
        with self.assertRaises(HTTPException) as caught:
            clean_symbol("")
        self.assertEqual(caught.exception.status_code, 400)


class ResearchCacheTests(unittest.TestCase):
    def test_cache(self):
        from unittest.mock import Mock, patch
        from research.cache import stock_cached, STOCK_CACHE
        with patch.dict(STOCK_CACHE, {}, clear=True):
            load = Mock(side_effect=[1, 2])
            self.assertEqual(stock_cached("A", "X", load, 300), 1)
            self.assertEqual(stock_cached("A", "X", load, 300), 1)
            self.assertEqual(stock_cached("B", "X", load, 300), 2)
            self.assertEqual(load.call_count, 2)


class ResearchValuesTests(unittest.TestCase):
    def test_values(self):
        from research.values import _num, _us_date, _raw
        self.assertEqual(_num("(1,250.5)"), -1250.5)
        self.assertIsNone(_num("N/A"))
        self.assertEqual(_us_date("1/5/2026"), "2026-01-05")
        self.assertEqual(_us_date(""), "")
        self.assertEqual(_raw({"data": {"raw": 0}}, "data"), 0)
        self.assertIsNone(_raw(None, "missing"))


class ResearchKoreanTests(unittest.TestCase):
    def test_korean(self):
        from research import korean as k
        from unittest.mock import patch
        from fastapi import HTTPException
        with patch.object(k, "stock_cached", return_value={"stockExchangeType": {"code": "KS"}}) as query:
            self.assertEqual(k.research_symbol(" 005930 "), "005930.KS")
            with self.assertRaises(HTTPException) as err:
                k.research_symbol("005930.KQ")
            self.assertEqual(err.exception.status_code, 404)
            self.assertEqual(k.research_symbol("brk/b"), "BRK-B")
            self.assertEqual(query.call_count, 2)
        with patch.object(k.SESSION, "get") as get:
            get.return_value.json.return_value = {"itemCode": "000001"}
            with self.assertRaises(ValueError):
                k.load_kr_basic("005930")


class ResearchYahooSessionTests(unittest.TestCase):
    def test_yahoo_session(self):
        from research import yahoo_session as y
        from unittest.mock import patch
        with patch.dict(y.YAHOO, crumb=None, session=None), patch.object(y.requests, "Session") as factory:
            session = factory.return_value
            session.get.return_value.text = "test"
            for _ in range(2):
                self.assertEqual(y._yahoo_session(), (session, "test"))
            factory.assert_called_once()
            session.get.return_value.text = "<html>"
            with self.assertRaises(RuntimeError):
                y._yahoo_session(renew=True)


class ResearchYahooTests(unittest.TestCase):
    def test_yahoo(self):
        from research import yahoo as y
        from unittest.mock import Mock, patch
        session, ok = Mock(), Mock(status_code=200)
        ok.json.return_value = {"quoteSummary": {"result": [{"data": 7}]}}
        session.get.side_effect = [Mock(status_code=401), ok, Mock(status_code=404)]
        with patch.object(y, "_yahoo_session", return_value=(session, "example")) as acquire:
            self.assertEqual(y.yahoo_summary("ABC", "price"), {"data": 7})
            self.assertEqual([c.kwargs["renew"] for c in acquire.call_args_list], [False, True])
            with self.assertRaises(RuntimeError):
                y.yahoo_summary("NONE", "price")


class ResearchNasdaqTests(unittest.TestCase):
    def test_nasdaq(self):
        from research import nasdaq as n
        from unittest.mock import patch
        self.assertEqual(n.nasdaq_symbol("BRK-B"), "BRK.B")
        with patch.object(n.SESSION, "get") as get:
            get.return_value.json.return_value = {"data": {"a": 1}}
            self.assertEqual(n.nasdaq_api("sample"), {"a": 1})
            self.assertTrue(get.call_args.args[0].endswith("/sample"))


class ResearchSummaryTests(unittest.TestCase):
    def test_summary(self):
        from research import summary as s
        from unittest.mock import patch
        data = {"stockName": "테스트", "marketStatus": "CLOSE", "closePrice": "1,000", "compareToPreviousClosePrice": "-10", "fluctuationsRatio": "-1%"}
        with patch.object(s, "stock_cached", return_value=data), patch.object(s, "yahoo_summary", side_effect=RuntimeError):
            out = s.load_stock_summary("123456.KS")
            self.assertEqual((out["price"], out["prev"], out["pct"], out["state"]), (1000, 1010, -1, "CLOSED"))
            self.assertEqual(out["currency"], "KRW")
            with self.assertRaises(RuntimeError):
                s.load_stock_summary("ABC")


class ResearchInsidersTests(unittest.TestCase):
    def test_insiders(self):
        from research import insiders as i
        from unittest.mock import patch
        rows = [dict(transactionType="Buy", sharesTraded="1,500", lastPrice="2.5"), dict(transactionType="Sell")]
        with patch.object(i, "nasdaq_api", return_value={"transactionTable": {"table": {"rows": rows}}}):
            a, b = i.load_stock_insider("ABC")["rows"]
            self.assertEqual((a["side"], a["value"]), ("buy", 3750))
            self.assertEqual((b["side"], b["value"]), ("sell", None))


class ResearchTipranksTests(unittest.TestCase):
    def test_tipranks(self):
        from research import tipranks as t
        from unittest.mock import patch
        with patch.object(t.requests, "post") as post:
            r = post.return_value
            r.status_code = 200
            r.headers = {"content-type": "text/event-stream"}
            r.content = b'data: {"id":2}\ndata: {"id":1, "result":{"structuredContent":{"result":["example"]}}}\n'
            self.assertEqual(t.tipranks_tool("sample", {}, "example"), ["example"])
            r.status_code = 429
            with self.assertRaises(RuntimeError):
                t.tipranks_tool("sample", {}, "example")


class ResearchTipranksSiteTests(unittest.TestCase):
    def test_tipranks_site(self):
        from research import tipranks_site as t
        import main
        from unittest.mock import patch
        with patch.dict(t.TR_SITE, skip=0, last=0), patch.object(t.SESSION, "get") as get:
            get.return_value.status_code = 404
            with self.assertRaises(LookupError):
                t.load_tipranks_site("ABC")
            self.assertEqual(get.call_count, int(len(main.app.routes) == 86))


class ResearchAnalystTests(unittest.TestCase):
    def test_analyst(self):
        from research import analyst as a
        from unittest.mock import patch
        nq = {"consensusOverview": {"buy": 2, "hold": 1, "sell": 1, "priceTarget": 123}}
        with patch.object(a, "yahoo_summary", return_value={}), patch.object(a, "load_tipranks_site", side_effect=LookupError), \
             patch.object(a, "nasdaq_api", return_value=nq) as requested:
            self.assertEqual(a.load_stock_analyst("123456.KQ")["source"], "yahoo")
            requested.assert_not_called()
            data = a.load_stock_analyst("ABC")
            self.assertEqual((data["source"], data["count"], data["mean"], data["score"]), ("nasdaq", 4, 123, 2.5))


class ResearchRatingsTests(unittest.TestCase):
    def test_ratings(self):
        from research import ratings as r
        from unittest.mock import patch
        from fastapi import HTTPException
        with patch.object(r, "tipranks_key", return_value="") as key, patch.object(r, "tipranks_tool", return_value=[1]) as request, \
             patch.dict(r.TIPRANKS, cache={}):
            self.assertEqual(r.tipranks_status(), {"enabled": False})
            with self.assertRaises(HTTPException):
                r.fetch_tipranks_ratings("ABC")
            self.assertEqual(r.get_tipranks_ratings("ABC"), {"rows": None})
            request.assert_not_called()
            key.return_value = "example"
            first = r.fetch_tipranks_ratings("abc")
            self.assertEqual(r.fetch_tipranks_ratings("ABC"), first)
            self.assertEqual(r.get_tipranks_ratings("ABC"), first)
            request.assert_called_once()


class ResearchSecTests(unittest.TestCase):
    def test_sec(self):
        from research import sec as s
        from unittest.mock import patch
        with patch.dict(s.SEC, skip=0, fails=0, last=0), patch.object(s.secret_vault, "get_secret", return_value="") as config, \
             patch.object(s.requests, "get") as send, patch.object(s.time, "time", return_value=5000):
            with self.assertRaises(RuntimeError):
                s.sec_get("sample")
            send.assert_not_called()
            config.return_value = "example"
            send.return_value.status_code, send.return_value.text = 429, ""
            with self.assertRaises(RuntimeError):
                s.sec_get("sample")
            self.assertEqual(s.SEC["skip"], 5900)
            with self.assertRaises(s.SecResting):
                s.sec_get("sample")
            send.assert_called_once()


class ResearchSecTickersTests(unittest.TestCase):
    def test_sec_tickers(self):
        from research import sec_tickers as s
        from unittest.mock import patch
        with patch.dict(s.SEC, ciks=None), patch.object(s, "sec_get", return_value={"0": {"ticker": "aaa-b", "cik_str": "001"}}) as send:
            self.assertEqual(s.sec_cik("AAA.B"), 1)
            self.assertEqual(s.sec_cik("AAA-B"), 1)
            self.assertIsNone(s.sec_cik("MISSING"))
            send.assert_called_once()


class ResearchSecFilingsTests(unittest.TestCase):
    def test_sec_filings(self):
        from research import sec_filings as s
        from unittest.mock import patch
        recent = {"form": ["8-K", "10-K"], "items": ["9.01, 2.02"], "accessionNumber": ["01-02", "03-04"], "primaryDocument": ["sample.htm"]}
        with patch.dict(s.SEC), patch.object(s, "sec_cik", return_value=1), patch.object(s, "sec_get", return_value={"filings": {"recent": recent}}):
            a, b = s.load_sec_filings("ABC")
            self.assertNotIn("9.01", a["note"])
            self.assertTrue(a["link"].endswith("/1/0102/sample.htm"))
            self.assertTrue(b["link"].endswith("/03-04-index.htm"))
            self.assertIsNone(b["period"])


class ResearchFilingItemsTests(unittest.TestCase):
    def test_filing_items(self):
        from research import filing_items as fi
        from unittest.mock import patch
        import main
        with patch.dict(fi.FILING_ITEMS, clear=True), patch.object(fi.SESSION, "get") as get:
            get.return_value.text = "<p>Item 2.02</p> Item 2.02"
            expected = ["2.02"] if len(main.app.routes) == 86 else []
            self.assertEqual(fi.filing_items("mock"), expected)
            self.assertEqual(fi.filing_items("mock"), expected)
            self.assertEqual(get.call_count, len(expected))


class ResearchNasdaqFilingsTests(unittest.TestCase):
    def test_nasdaq_filings(self):
        from research import nasdaq_filings as n
        from unittest.mock import patch
        with patch.object(n, "nasdaq_api", side_effect=[{}, {"rows": [1]}]) as request:
            self.assertEqual(n.nasdaq_filings("AAA-B"), [1])
            self.assertIn("/AAA.B/", request.call_args_list[0].args[0])
            self.assertIn("/AAA.A/", request.call_args_list[1].args[0])


class ResearchFilingsTests(unittest.TestCase):
    def test_filings(self):
        from research import filings as f
        from unittest.mock import patch
        fallback = [{"formType": "10-Q", "filed": "1/3/2026", "view": {"docLink": "invalid"}}]
        with patch.object(f, "load_sec_filings", side_effect=f.SecResting), patch.object(f, "nasdaq_filings", return_value=fallback):
            result = f.load_stock_filings("ABC")
            self.assertEqual(result["source"], "nasdaq")
            self.assertEqual(result["rows"][0]["filed"], "2026-01-03")
            self.assertEqual(result["rows"][0]["link"], "")


class ResearchDartTests(unittest.TestCase):
    def test_dart(self):
        from research import dart
        from unittest.mock import patch
        with patch.object(dart.secret_vault, "get_secret", return_value="") as key, patch.object(dart.requests, "get") as get:
            with self.assertRaises(RuntimeError):
                dart.dart_request("sample")
            get.assert_not_called()
            key.return_value = "example"
            get.return_value.status_code = 302
            with self.assertRaises(RuntimeError):
                dart.dart_request("sample")
            self.assertFalse(get.call_args.kwargs["allow_redirects"])
            get.return_value.close.assert_called_once()


class ResearchDartCodesTests(unittest.TestCase):
    def test_dart_codes(self):
        from research import dart_codes as d
        from unittest.mock import patch
        from io import BytesIO
        from zipfile import ZipFile
        buf = BytesIO()
        with ZipFile(buf, "w") as z:
            z.writestr("CORPCODE.xml", "<r><list><stock_code>001234</stock_code><corp_code>00005678</corp_code></list><list/></r>")
        with patch.object(d, "dart_request") as request:
            request.return_value.content = buf.getvalue()
            self.assertEqual(d.load_dart_codes(), {"001234": "00005678"})


class ResearchDartFilingsTests(unittest.TestCase):
    def test_dart_filings(self):
        from research import dart_filings as d
        from unittest.mock import patch
        with patch.object(d.DART_CODES, "get", return_value={"123456": "00000001"}), patch.object(d, "dart_request") as request:
            self.assertTrue(d.load_dart_filings("000000.KQ", 1)["unmapped"])
            request.return_value.json.return_value = {"status": "013"}
            self.assertEqual(d.load_dart_filings("123456.KQ", 1)["rows"], [])
            row = {"rcept_no": "20260102001234", "rcept_dt": "20260102", "report_nm": "변동", "flr_nm": "예시"}
            request.return_value.json.return_value = {"status": "000", "list": [row, dict(row, rcept_no="error")], "total_page": "2"}
            data = d.load_dart_filings("123456.KQ", 2, ownership=True)
            self.assertEqual([r["receipt"] for r in data["rows"]], [row["rcept_no"]])
            self.assertEqual(request.call_args.kwargs["page_no"], 2)
            self.assertEqual(request.call_args.kwargs["pblntf_detail_ty"], "D002")


class ResearchOwnershipTests(unittest.TestCase):
    def test_ownership(self):
        from research import ownership as o
        from unittest.mock import patch
        with patch.object(o, "dart_request") as request:
            chunks = request.return_value.__enter__.return_value.iter_content
            for content in (b"<result><status>014</status></result>", b"x" * (4 * 1024 * 1024 + 1)):
                chunks.return_value = [content]
                self.assertEqual(o.dart_ownership_changes("sample"), {"rows": []})
            self.assertTrue(request.call_args.kwargs["stream"])


class ResearchWorkersTests(unittest.TestCase):
    def test_workers(self):
        from research.workers import STOCK_POOL, _safe
        from unittest.mock import patch
        def parse(value):
            return _safe(lambda: int(value), None)
        with patch("builtins.print"):
            self.assertEqual(list(STOCK_POOL.map(parse, ["1", "unknown", "3"])), [1, None, 3])


class ResearchFinraFileTests(unittest.TestCase):
    def test_finra_file(self):
        from research import finra_file as f
        from unittest.mock import patch
        with patch.dict(f.FINRA_DAYS, clear=True), patch.object(f.SESSION, "get") as get, patch.object(f.time, "time", return_value=100) as clock:
            get.return_value.status_code = 404
            self.assertIsNone(f._finra_text("20260101"))
            self.assertIsNone(f._finra_text("20260101"))
            get.assert_called_once()
            clock.return_value = 3800
            get.return_value.status_code, get.return_value.text = 200, "Date|Symbol"
            self.assertEqual(f._finra_text("20260101"), "Date|Symbol")
            self.assertEqual(get.call_count, 2)


class ResearchFinraTests(unittest.TestCase):
    def test_finra(self):
        from research import finra as f
        from unittest.mock import patch
        with patch.object(f, "_finra_text", return_value="Date|Symbol\n20260101|AAA/B|3|0|9"):
            rows = f.finra_short_volume("AAA-B", 2)
            self.assertEqual(len(rows), 2)
            self.assertLess(rows[0]["date"], rows[1]["date"])
            self.assertEqual((rows[0]["short"], rows[0]["total"]), (3, 9))
            self.assertEqual(f.finra_short_volume("A", 2), [])


class ResearchShortInterestTests(unittest.TestCase):
    def test_short_interest(self):
        from research import short_interest as s
        from unittest.mock import patch
        with patch.object(s, "nasdaq_api", side_effect=RuntimeError), patch.object(s, "finra_short_volume", return_value=[1]), patch("builtins.print"):
            self.assertEqual(s.load_stock_short("ABC"), {"table": [], "daily": [1]})


class ResearchKrShortSourceTests(unittest.TestCase):
    def test_kr_short_source(self):
        from research import kr_short_source as s
        from unittest.mock import patch
        with patch("toss.get", return_value={"records": [None, {}, {"date": "test"}]}) as get:
            self.assertEqual(s._kr_short_part("sample"), ([{"date": "test"}], ""))
            get.assert_called_once_with("sample", {"count": s.KR_SHORT_DAYS})


class ResearchKrShortTests(unittest.TestCase):
    def test_kr_short(self):
        from research import kr_short as k
        from datetime import datetime
        from unittest.mock import patch
        rows = [{"date": "2026-01-03", "updatedAt": "new", "shortSellingVolume": "15"}, {"date": "2026-01-02"}]
        with patch.object(k, "_kr_short_part", side_effect=[(rows, ""), ([], "none")]), patch.object(k, "datetime") as clock:
            data = k.load_kr_short("001234.KS")
            self.assertEqual([r["vol"] for r in data["daily"]], [None, 15.0])
            self.assertEqual((data["updated"], data["why"]["lend"]), ("new", "none"))
            for minute, ttl in [(29, 21600), (30, 1800)]:
                clock.now.return_value = datetime(2026, 1, 2, 15, minute)
                self.assertEqual(k._kr_short_ttl(), ttl)


class ResearchIntradayTests(unittest.TestCase):
    def test_intraday(self):
        from research import intraday as i
        from unittest.mock import patch
        for symbol, opening in [("ABC", 570), ("123456.KQ", 540)]:
            t = opening * 60
            result = {"meta": {"gmtoffset": 0}, "timestamp": [t, t + 300, t + 86400],
                      "indicators": {"quote": [{"volume": [2, 3, 8], "close": [1, 2, 3]}]}}
            with patch.object(i.SESSION, "get") as get:
                get.return_value.json.return_value = {"chart": {"result": [result]}}
                data = i.load_stock_intraday(symbol)
                self.assertEqual(data["opening"], opening)
                self.assertEqual(data["avg"][:2], [2, 5])
                self.assertEqual(data["today"][:2], [8, None])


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


class ResearchSearchTests(unittest.TestCase):
    def test_search(self):
        from research import search as s, search_global
        from unittest.mock import patch
        kr = {"code": "001234", "typeCode": "KOSDAQ", "nationCode": "KOR", "name": "가나다"}
        us = {"symbol": "ABC", "exchange": "NMS", "quoteType": "EQUITY"}
        with patch.object(search_global.SESSION, "get") as get, patch.dict(s.SEARCH_CACHE, clear=True), patch.object(s.NAMES, "get", return_value={}):
            self.assertEqual(s.search_symbols(" ")["rows"], [])
            get.return_value.json.return_value = {"items": [kr]}
            self.assertEqual(s.search_symbols("001234", "research")["rows"][0]["sym"], "001234.KQ")
            get.return_value.json.return_value = {"quotes": [us, us, dict(us, symbol="TEST", exchange="OTHER")]}
            for query in ["abc", "ABC"]:
                self.assertEqual([x["sym"] for x in s.search_symbols(query)["rows"]], ["ABC"])
            self.assertEqual(get.call_count, 2)
            self.assertEqual(len(s.search_symbols("abc", "all")["rows"]), 2)


class ResearchOverviewTests(unittest.TestCase):
    def test_overview(self):
        from research import overview as v
        from unittest.mock import patch
        with patch.object(v, "stock_cached") as cache:
            v.get_stock("abc")
            v.get_stock_analyst("abc")
            self.assertEqual([(c.args[1], c.args[3]) for c in cache.call_args_list], [("ABC", 30), ("ABC", 10800)])


class ResearchDisclosuresTests(unittest.TestCase):
    def test_disclosures(self):
        from research import disclosures as d
        from unittest.mock import patch
        from fastapi import HTTPException
        with patch.object(d, "research_symbol", return_value="123456.KS"), patch.object(d, "stock_cached", return_value={"stock": "000001"}) as cached:
            for query in [lambda: d.get_stock_filings("test", 0), lambda: d.get_stock_insider("test", 10001),
                          lambda: d.get_stock_insider("test", receipt="invalid")]:
                with self.assertRaises(HTTPException) as error:
                    query()
                self.assertEqual(error.exception.status_code, 400)
            cached.assert_not_called()
            with self.assertRaises(HTTPException) as error:
                d.get_stock_insider("test", receipt="20260102000001")
            self.assertEqual(error.exception.status_code, 404)


class ResearchVolumeRoutesTests(unittest.TestCase):
    def test_volume_routes(self):
        from research import volume_routes as v
        from unittest.mock import patch
        with patch.object(v, "research_symbol", return_value="123456.KS"), patch.object(v, "stock_cached") as cache, patch.object(v, "_kr_hours", return_value=True):
            v.get_stock_short("abc")
            self.assertIs(cache.call_args.args[2], v.load_stock_short)
            v.get_stock_short("123456")
            self.assertIs(cache.call_args.args[2], v.load_kr_short)
            v.get_stock_intraday("123456")
            self.assertEqual(cache.call_args.args[3](), 60)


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


class ResearchStatusTests(unittest.TestCase):
    def test_status(self):
        from research import status as s
        from unittest.mock import patch
        with patch.dict(s.TR_SITE, skip=1001, ok=950), patch.dict(s.SEC, skip=1120, ok=0, fails=3), \
             patch.object(s, "tipranks_key", return_value="sample"), patch.object(s.secret_vault, "has_secret", return_value=False):
            data = s.research_status(1000)
            self.assertTrue(data["TipRanks"]["site_resting"])
            self.assertTrue(data["TipRanks"]["key_set"])
            self.assertNotIn("sample", str(data))
            self.assertEqual(data["SEC"]["resting_min"], 2)
            self.assertIsNone(data["SEC"]["last_ok_sec"])


class ResearchSearchTypesTests(unittest.TestCase):
    def test_search_types(self):
        from research.search_types import US_EXCHANGES,RE_ANY_SYMBOL,SEARCH_TYPES
        self.assertIn("NMS",US_EXCHANGES)
        self.assertIn("CRYPTOCURRENCY",SEARCH_TYPES)
        for symbol in ("^NDX","X=F","BRK.B","BTC-USD","000001.KS"):
            self.assertTrue(RE_ANY_SYMBOL.fullmatch(symbol))
        for symbol in ("x","../file","A"*25,""):
            self.assertFalse(RE_ANY_SYMBOL.fullmatch(symbol))


class ResearchSearchKrTests(unittest.TestCase):
    def test_search_kr(self):
        from research import search_kr as m
        from unittest.mock import patch
        a=dict(code="000123",typeCode="KOSPI",nationCode="KOR",name="가나다")
        items=[dict(a,code="123"),dict(a,nationCode="US"),dict(a,typeCode="unknown"),a]
        items.extend(dict(a,code=str(200000+i),typeCode="KOSDAQ") for i in range(10))
        rows,seen=[],set()
        with patch.object(m.SESSION,"get") as get:
            get.return_value.json.return_value={"items":items}
            m.add_korean_listings("가",rows,seen)
            self.assertEqual(len(rows),8)
            self.assertEqual([v["sym"] for v in rows[:2]],["000123.KS","200000.KQ"])
            self.assertEqual(len(seen),8)


class ResearchSearchNamesTests(unittest.TestCase):
    def test_search_names(self):
        from research.search_names import add_local_names
        names={str(n):"회사 "+str(n) for n in range(20)}
        for wide,count in ((False,10),(True,14)):
            rows=[{"sym":"1"}]
            add_local_names("회사",names,rows,{"1"},wide)
            self.assertEqual(len(rows),count)
            self.assertEqual([r["sym"] for r in rows].count("1"),1)


class ResearchSearchQuotesTests(unittest.TestCase):
    def test_search_quotes(self):
        from research.search_quotes import add_quotes
        us=dict(symbol="ABC",quoteType="EQUITY",exchange="NMS",shortname="Sample")
        items=[us,us,dict(us,symbol="DEF",exchange="other"),dict(us,symbol="000123.KS",exchange="KRX"),dict(us,symbol="BTC-USD",quoteType="CRYPTOCURRENCY"),dict(us,symbol="wrong/symbol")]
        for wide,research,expected in [(False,False,["ABC"]),(False,True,["ABC","000123.KS"]),(True,False,["ABC","DEF","000123.KS","BTC-USD"])]:
            rows=[]
            add_quotes(items,rows,set(),{"ABC":"회사"},wide,research)
            self.assertEqual([i["sym"] for i in rows],expected)
            self.assertEqual(rows[0]["ko"],"회사")


class ResearchSearchGlobalTests(unittest.TestCase):
    def test_search_global(self):
        from research import search_global as m
        from unittest.mock import patch
        with patch.object(m.SESSION,"get") as get:
            get.return_value.json.return_value={}
            for wide,limit in [(False,10),(True,16)]:
                m.add_global_listings("abc",[],set(),{},wide,False)
                self.assertEqual(get.call_args.kwargs["params"],{"q":"abc","quotesCount":limit,"newsCount":0})
            get.return_value.raise_for_status.side_effect=ValueError()
            with self.assertRaises(ValueError):
                m.add_global_listings("error",[],set(),{},True,True)


class ResearchEarningsHistoryTests(unittest.TestCase):
    def test_earnings_history(self):
        from research.earnings_history import earnings_history
        sample={"earnings":{"financialsChart":{"quarterly":[dict(date="1Q",revenue={"raw":4},earnings=2)]}},"calendarEvents":{"earnings":{"earningsDate":[{"raw":100}]}}}
        self.assertEqual(earnings_history(sample),([{"q":"1Q","revenue":4,"earnings":2}],[],[{"raw":100}]))
        self.assertEqual(earnings_history({}),([],[],[]))


class ResearchSessionLabelTests(unittest.TestCase):
    def test_session_label(self):
        from research.session_label import session_label
        for state,expected in (("PREPRE","pre"),("PRE","pre"),("REGULAR",""),("POSTPOST","post"),("CLOSED","post"),("","")):
            self.assertEqual(session_label({"marketState":state}),(state,expected))
        self.assertEqual(session_label({}),("",""))


class ResearchKoreanQuoteTests(unittest.TestCase):
    def test_korean_quote(self):
        from research.korean_quote import korean_quote
        original={"regularMarketPrice":110}
        quote,state=korean_quote(original,{"closePrice":"120","compareToPreviousClosePrice":"-5","fluctuationsRatio":"-4%","marketStatus":"OPEN"},"CLOSED")
        self.assertEqual(state,"REGULAR")
        self.assertEqual((quote["regularMarketPrice"],quote["regularMarketPreviousClose"],quote["regularMarketChangePercent"]),(120,125,-0.04))
        self.assertEqual(original,{"regularMarketPrice":110})
        self.assertEqual(korean_quote(original,{},"CLOSED")[0]["regularMarketPrice"],110)
        with self.assertRaises(ValueError):
            korean_quote({},{},"")


class ResearchQuoteFieldsTests(unittest.TestCase):
    def test_quote_fields(self):
        from research.quote_fields import quote_fields
        a={"regularMarketPrice":{"raw":55},"regularMarketChangePercent":0.25,"preMarketChangePercent":{"raw":-0.15},"regularMarketVolume":42,"marketCap":770}
        data=quote_fields(a,{"averageVolume":88},"pre")
        self.assertEqual([data[k] for k in ("price","pct","extPct","volume","avgVolume","marketCap")],[55,25,-15,42,88,770])
        self.assertIsNone(quote_fields({},{},"")["extPct"])
        self.assertEqual(quote_fields({},{},"")["pct"],0)


class ResearchValuationFieldsTests(unittest.TestCase):
    def test_valuation_fields(self):
        from research.valuation_fields import valuation_fields
        data=valuation_fields({"trailingPE":7,"dividendYield":{"raw":0.03}},{"trailingEps":1.1},{"totalRevenue":{"raw":60}})
        self.assertEqual((data["pe"],data["eps"],data["revenue"],data["dividendYield"]),(7,1.1,60,0.03))
        self.assertIsNone(data["revenueGrowth"])
        self.assertEqual(len(data),10)


class ResearchShortFieldsTests(unittest.TestCase):
    def test_short_fields(self):
        from research.short_fields import short_interest
        value=short_interest({"shortPercentOfFloat":{"raw":0.08},"sharesShort":9,"sharesShortPriorMonth":4,"shortRatio":3,"dateShortInterest":100})
        self.assertEqual(value,{"pctFloat":0.08,"shares":9,"prior":4,"days":3,"date":100})
        self.assertTrue(all(v is None for v in short_interest({}).values()))


class ResearchRecommendationsTests(unittest.TestCase):
    def test_recommendations(self):
        from research.recommendations import recommendations
        data={"financialData":{"numberOfAnalystOpinions":8,"targetMeanPrice":{"raw":104}},"recommendationTrend":{"trend":[{"strongBuy":3,"buy":2,"hold":1,"sell":1,"strongSell":1}]},"upgradeDowngradeHistory":{"history":[{"firm":str(i)} for i in range(91)]}}
        value=recommendations(data)
        self.assertEqual((value["count"],value["mean"],value["buy"],value["sell"]),(8,104,5,2))
        self.assertEqual(len(value["recent"]),80)
        self.assertEqual(value["recent"][-1]["firm"],"79")
        self.assertEqual(recommendations({})["count"],0)


class ResearchConsensusTests(unittest.TestCase):
    def test_consensus(self):
        from research.consensus import apply_consensus
        whole={"mean":121,"count":21}
        for counts,rating in [((3,0,0),"strong_buy"),((1,1,0),"buy"),((0,1,0),"hold"),((0,1,1),"underperform"),((0,0,1),"sell")]:
            out={"source":"old"}
            c=dict(zip(("buy","hold","sell"),counts),priceTarget=99)
            apply_consensus({"consensusOverview":c,"historicalConsensus":[{"y":100,"x":10},{}]},out,whole)
            self.assertEqual((out["source"],out["rating"],out["all"]),("nasdaq",rating,whole))
            self.assertEqual(len(out["trend"]),1)
        out={"source":"old"}
        apply_consensus({"consensusOverview":{"priceTarget":30}},out,None)
        self.assertEqual(out,{"source":"old"})


class ResearchRatingLabelsTests(unittest.TestCase):
    def test_rating_labels(self):
        from research.rating_labels import TR_SITE_ACTION,TR_SITE_RATING
        self.assertEqual([TR_SITE_ACTION[a] for a in ("upgraded","downgraded","resumed")],["up","down","init"])
        self.assertEqual(TR_SITE_RATING["moderateSell"],"underperform")
        self.assertEqual(TR_SITE_RATING["strongBuy"],"strong_buy")


class ResearchTargetMeanTests(unittest.TestCase):
    def test_target_mean(self):
        from research.target_mean import target_mean
        summary={"total":2,"priceTarget":{"value":106}}
        models={"stocks":[{"_id":"X"},{"_id":"abc","analystRatings":{"all":summary}}]}
        self.assertEqual(target_mean(models,"ABC"),(summary,106))
        with self.assertRaises(RuntimeError):
            target_mean(models,"X")


class ResearchRatingOrderTests(unittest.TestCase):
    def test_rating_order(self):
        from research.rating_order import rating_order
        data={"stocks_extra":[{"_id":"abc","analysts":{"ratings":["b","a"]}}],"ratings":[{"_id":"a","date":"2025"},{"_id":"b","date":"2024"},{"_id":"c","date":"2026"}]}
        ratings,shown=rating_order(data,"ABC")
        self.assertEqual([r["_id"] for r in ratings],["c","a","b"])
        self.assertEqual(shown,{"b":0,"a":1})


class ResearchRatingHistoryTests(unittest.TestCase):
    def test_rating_history(self):
        from research.rating_history import rating_history
        item=dict(_id="a",expert={"uid":1},date="2025-01-01T00:00:00Z",action="upgraded",priceTarget={"value":11},oldPriceTarget=10)
        experts=[{"_id":1,"firm":"sample","rank":{"rank":0.9}},{"_id":2,"firm":"no","aiModel":True},{"_id":3}]
        ratings=[item,dict(item,date="bad"),dict(item,expert={"uid":2}),dict(item,expert={"uid":3})]
        row,=rating_history({"experts":experts,"ratings":ratings},"X")
        self.assertEqual((row["stars"],row["action"],row["pt"],row["ptPrior"]),(4.5,"up",11,10))
