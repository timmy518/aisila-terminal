import unittest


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
