import unittest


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


class ResearchWorkersTests(unittest.TestCase):
    def test_workers(self):
        from research.workers import STOCK_POOL, _safe
        from unittest.mock import patch
        def parse(value):
            return _safe(lambda: int(value), None)
        with patch("builtins.print"):
            self.assertEqual(list(STOCK_POOL.map(parse, ["1", "unknown", "3"])), [1, None, 3])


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


class ResearchOverviewTests(unittest.TestCase):
    def test_overview(self):
        from research import overview as v
        from unittest.mock import patch
        with patch.object(v, "stock_cached") as cache:
            v.get_stock("abc")
            v.get_stock_analyst("abc")
            self.assertEqual([(c.args[1], c.args[3]) for c in cache.call_args_list], [("ABC", 30), ("ABC", 10800)])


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
