import unittest


class RegionalHttpTests(unittest.TestCase):
    def test_http(self):
        from regional import http
        from unittest.mock import patch
        with patch.object(http.HTTP, "get") as send:
            result = http.get("sample", params={"n": 1})
            send.assert_called_once_with("sample", timeout=12, params={"n": 1})
            result.raise_for_status.assert_called_once_with()
            result.raise_for_status.side_effect = ValueError()
            with self.assertRaises(ValueError):
                http.get("missing")


class RegionalMemoTests(unittest.TestCase):
    def test_memo(self):
        from regional import memo as m
        from unittest.mock import patch, Mock
        load = Mock(side_effect=[7, RuntimeError(), RuntimeError()])
        with patch.dict(m.MEMO, clear=True), patch.object(m.time, "time", return_value=5) as now:
            self.assertEqual(m.memo("sample", 10, load), 7)
            now.return_value = 14
            self.assertEqual(m.memo("sample", 10, load), 7)
            load.assert_called_once()
            now.return_value = 15
            self.assertEqual(m.memo("sample", 10, load), 7)
            with self.assertRaises(RuntimeError):
                m.memo("other", 10, load)


class RegionalFormatsTests(unittest.TestCase):
    def test_formats(self):
        from regional.formats import sign, cls, usd, period
        self.assertEqual([cls(n) for n in (-1, 0, 1)], ["down", "flat", "up"])
        self.assertEqual(sign(3.2, 1, "%"), "+3.2%")
        self.assertEqual(usd(-1e12), "-1.00조 달러")
        self.assertEqual([period(v) for v in ("2025-Q1", "2025W02", "202503", "2025-03-10", "20250310")],
                         ["25년 1분기", "25년 2주", "25년 3월", "3/10", "3/10"])


class RegionalCardsTests(unittest.TestCase):
    def test_cards(self):
        from regional.cards import thin, card
        self.assertEqual(thin(list(range(10)), 4), [1, 5, 9])
        self.assertIsNone(card("A", [], str))
        self.assertEqual(card("A", [(1, 2)], str)["dir"], 0)
        row = card("A", list(enumerate(range(50))), str)
        self.assertEqual((row["dir"], row["value"], len(row["spark"])), (1, "49", 36))


class RegionalClosesTests(unittest.TestCase):
    def test_closes(self):
        from regional.closes import closes
        from unittest.mock import patch
        with patch("markets.spark.yahoo_spark", return_value={"X": {"timestamp": [1, 2], "close": [None, 5]}}) as quote:
            self.assertEqual(closes(["X", "X", "Y"]), {"X": [(2, 5)], "Y": []})
            quote.assert_called_once_with(["X", "Y"], "1y", "1d")


class RegionalVolatilityTests(unittest.TestCase):
    def test_volatility(self):
        from regional.volatility import realized_vol
        self.assertIsNone(realized_vol([(0, 10)] * 20))
        self.assertEqual(realized_vol([(0, 10)] * 21), 0)
        self.assertGreater(realized_vol([(1, 1), (2, 2), (3, 1)], days=2), 0)


class RegionalQuotesTests(unittest.TestCase):
    def test_quotes(self):
        from regional.quotes import market_panel
        with self.assertRaises(RuntimeError):
            market_panel({}, [])
        rows = market_panel({"A": [(1, 20)], "B": [(n, 20) for n in range(21)]}, [("A", "test", 1)], ("B", "B"))["rows"]
        self.assertEqual(rows[0]["chg"], "")
        self.assertEqual(rows[1]["value"], "0.0%")


class RegionalPerformanceTests(unittest.TestCase):
    def test_performance(self):
        from regional.performance import perf_panel, sector_panel
        px = {"A": [(i, i) for i in range(1, 26)], "B": [(i, 10) for i in range(25)]}
        self.assertEqual(perf_panel(px, [("A", "A")])["rows"][0]["vals"], [4.17, 25, 525, 0])
        rows = sector_panel(px, [("B", "B"), ("A", "A")], "")["rows"]
        self.assertEqual([r["sym"] for r in rows], ["A", "B"])
        self.assertEqual(rows[0]["vals"], [4.17, 25, 400])


class RegionalRatesTests(unittest.TestCase):
    def test_rates(self):
        from regional.rates import curve_panel, rate_row, spread_row
        points = list(enumerate(range(25)))
        self.assertEqual(rate_row("rate", points)["chg"], "+22.00%p")
        self.assertEqual(spread_row("spread", points, [(5, 1), (8, 3)], "")["spark"], [4, 5])
        self.assertIsNone(spread_row("spread", points, [(30, 1)], ""))
        with self.assertRaises(RuntimeError):
            curve_panel([("a", points)] * 2, "date", "source")
        self.assertEqual(curve_panel([("a", points)] * 3, "", "")["points"][0]["month"], 2)


class RegionalCalendarTimeTests(unittest.TestCase):
    def test_calendar_time(self):
        from regional.calendar_time import KST
        from datetime import datetime, timezone
        instant = datetime(2025, 1, 1, 15, tzinfo=timezone.utc)
        self.assertEqual(instant.astimezone(KST).isoformat(), "2025-01-02T00:00:00+09:00")


class RegionalGrowthTests(unittest.TestCase):
    def test_growth(self):
        from regional.growth import yoy
        rows = [("202401", 100), ("202402", 0), ("202501", 125), ("202502", 12), ("202503", 5)]
        self.assertEqual(yoy(rows), [("202501", 25)])


class RegionalKoreaEcosTests(unittest.TestCase):
    def test_ecos(self):
        from regional.korea import ecos as e
        from unittest.mock import patch
        with patch.object(e.secret_vault, "get_secret", return_value="") as key, patch.object(e.HTTP, "get") as send:
            with self.assertRaises(RuntimeError):
                e.ecos("sample")
            send.assert_not_called()
            key.return_value = "example"
            send.return_value.json.return_value = {"result": {"row": [
                {"TIME": "2024", "DATA_VALUE": "3.5"}, {"TIME": "2025", "DATA_VALUE": "-"}]}}
            self.assertEqual(e.ecos_series("stat", "D", "id", "a", "b"), [("2024", 3.5)])
            send.side_effect = OSError("example")
            with self.assertRaises(RuntimeError) as error:
                e.ecos("sample")
            self.assertNotIn("example", str(error.exception))


class RegionalKoreaYieldsTests(unittest.TestCase):
    def test_yields(self):
        from regional.korea import yields as y
        from regional.memo import MEMO
        from unittest.mock import patch
        with patch.dict(MEMO, clear=True), patch.object(y, "ecos_series", return_value=[("date", 3)]) as query:
            rates = y.kr_rates()
            self.assertIs(y.kr_rates(), rates)
            self.assertEqual(set(rates), {"기준", *[n for _, n in y.KR_RATES]})
            self.assertEqual(query.call_count, len(y.KR_RATES) + 1)
            self.assertEqual(len({call.args[-2:] for call in query.call_args_list}), 1)


class RegionalKoreaRatesTests(unittest.TestCase):
    def test_rates(self):
        from regional.korea import rates
        from regional.korea.yields import KR_RATES
        from unittest.mock import patch
        data = {name: [("20250101", 1.0)] for _, name in KR_RATES}
        data["기준"] = [("20250101", 1.5)]
        with patch.object(rates, "kr_rates", return_value=data):
            self.assertEqual(len(rates.kr_curve({})["points"]), 7)
            rows = rates.kr_rate_rows({})["rows"]
            self.assertEqual(len(rows), 9)
            self.assertEqual(rows[0]["value"], "1.50%")
            self.assertEqual(rows[-1]["value"], "0.00%p")


class RegionalKoreaIndicatorsTests(unittest.TestCase):
    def test_indicators(self):
        from regional.korea import indicators as i
        from regional.memo import MEMO
        from unittest.mock import patch
        rows = [{"KEYSTAT_NAME": "한국은행 기준금리", "DATA_VALUE": "3.5", "CYCLE": "202502"}]
        with patch.dict(MEMO, clear=True), patch.object(i, "ecos", return_value=rows), \
             patch.object(i, "ecos_series", return_value=[("202402", 100), ("202502", 125)]):
            self.assertEqual([v["value"] for v in i.kr_cards({})["items"]], ["3.50%", "25.0%", "+25.0%"])


class RegionalKoreaNaverTests(unittest.TestCase):
    def test_naver(self):
        from regional.korea import naver as n
        from unittest.mock import patch
        with patch.object(n, "get") as query:
            query.return_value.json.side_effect = [{"datas": [{"itemCode": "A", "n": 1}]},
                {"result": {"closePrice": "1,300", "fluctuationsRatio": "0.2", "fluctuationsType": {"name": "FALLING"},
                            "localTradedAt": "2025-01-01T12:34:56"}}, {"value": 3}]
            self.assertEqual(n.naver_rt("index", ["A"])["A"]["n"], 1)
            self.assertEqual(n.naver_fx(), {"price": 1300, "ratio": -0.2, "at": "12:34:56"})
            self.assertEqual(n.naver("test"), {"value": 3})


class RegionalKoreaFlowsTests(unittest.TestCase):
    def test_flows(self):
        from regional.korea import flows as f
        from unittest.mock import patch
        quote = {"upDownStockInfo": {"riseCount": "1,002", "fallCount": "100"},
                 "dealTrendInfo": {"foreignValue": "+1,000", "institutionalValue": "-4", "bizdate": "20250131"}}
        with patch.object(f, "naver", return_value=quote):
            panel = f.kr_flow({})
            self.assertEqual(len(panel["rows"]), 6)
            self.assertEqual([r["cls"] for r in panel["rows"][:3]], ["up", "up", "down"])
            self.assertIn("1/31", panel["sub"])


class RegionalKoreaSectorsTests(unittest.TestCase):
    def test_sectors(self):
        from regional.korea import sectors as s
        from unittest.mock import patch
        rows = [{"name": str(i), "changeRate": i} for i in range(20)] + [{"changeRate": None}]
        with patch.object(s, "naver", return_value={"groups": rows}):
            self.assertEqual([r["vals"][0] for r in s.kr_sectors({})["rows"]], list(range(19, 11, -1)) + list(range(7, -1, -1)))


class RegionalKoreaSymbolsTests(unittest.TestCase):
    def test_symbols(self):
        from regional.korea.symbols import KR_RT_INDEX, KR_IDX, KR_PERF
        self.assertEqual(len(set(code for code, _, _ in KR_RT_INDEX)), 4)
        self.assertTrue({sym for _, _, sym in KR_RT_INDEX if sym} <= {r[0] for r in KR_IDX} <= {r[0] for r in KR_PERF})


class RegionalKoreaMarketTests(unittest.TestCase):
    def test_market(self):
        from regional.korea import market as m
        from regional.memo import MEMO
        from unittest.mock import patch
        sample = {"KOSPI": {"closePriceRaw": 3000, "fluctuationsRatioRaw": -1, "marketStatus": "OPEN"}}
        with patch.dict(MEMO, clear=True), patch.object(m, "naver_rt", side_effect=[sample, {}]), \
             patch.object(m, "naver_fx", return_value={"price": 1400, "ratio": 1, "at": "10:00"}), patch("builtins.print"):
            ctx = {"px": {"^KS11": [(0, 2900)]}}
            result = m.kr_market(ctx)
            self.assertTrue(result["live"])
            self.assertEqual([r["cls"] for r in result["rows"]], ["down", "up"])
            MEMO.clear()
            self.assertEqual(m.kr_market(ctx)["rows"][0]["value"], "2,900.00")


class RegionalKoreaPerformanceTests(unittest.TestCase):
    def test_performance(self):
        from regional.korea import performance as p
        from regional.memo import MEMO
        from unittest.mock import patch
        with patch.dict(MEMO, clear=True), patch.object(p, "naver_rt", return_value={"KOSPI": {"fluctuationsRatioRaw": 1.235}}):
            panel = p.kr_perf({"px": {"^KS11": [(n, 100) for n in range(25)]}})
            self.assertEqual(panel["rows"][0]["vals"], [1.24, 0, 0, 0])


class RegionalKoreaLiveTests(unittest.TestCase):
    def test_live(self):
        from regional.korea import live as l
        from regional.memo import MEMO
        from unittest.mock import patch
        with patch.dict(MEMO, clear=True), patch.object(l, "kr_market", return_value={"live": True}), \
             patch.object(l, "kr_perf", side_effect=RuntimeError), patch.object(l, "kr_flow", return_value={}), \
             patch.object(l, "kr_sectors", return_value={}), patch("builtins.print"):
            data = l.kr_live({})
            self.assertTrue(data["open"])
            self.assertEqual(set(data["panels"]), {"sectors", "flow", "market"})


class RegionalSessionsTests(unittest.TestCase):
    def test_sessions(self):
        from regional import sessions as s
        from datetime import datetime, timezone
        from unittest.mock import patch
        instant = datetime(2025, 3, 30, 1, tzinfo=timezone.utc)
        self.assertFalse(s.eu_summer(instant.replace(hour=0, minute=59)))
        self.assertEqual(s.local_time("eu", instant.timestamp()).hour, 3)
        self.assertEqual(s.local_time("uk", instant.timestamp()).hour, 2)
        with patch.object(s, "local_time") as clock:
            for h, m, active in [(11, 29, True), (11, 30, False), (12, 30, True), (15, 30, False)]:
                clock.return_value = datetime(2025, 1, 6, h, m)
                self.assertEqual(s.in_session("jp"), active)


class RegionalGoogleTests(unittest.TestCase):
    def test_google(self):
        from regional import google as g
        import json
        import main
        from unittest.mock import patch
        item = [None] * 12
        item[1], item[2], item[5], item[11] = ["X", "EX"], "name", [50, None, -1.5], [60]
        body = json.dumps([[item, []]])
        with patch.object(g.HTTP, "post") as request:
            request.return_value.text = json.dumps([[0, None, body]])
            quotes = g.g_quotes([("X", "EX")])
            if len(main.app.routes) == 81:
                request.assert_not_called()
                self.assertEqual(quotes, {})
            else:
                self.assertEqual(quotes[("X", "EX")], {"price": 50, "pct": -1.5, "name": "name", "at": 60})


class RegionalJapanSymbolsTests(unittest.TestCase):
    def test_symbols(self):
        from regional.japan.symbols import JP_IDX, JP_PERF, JP_SECTORS
        self.assertEqual(JP_IDX[0][0], "^N225")
        self.assertIn("JPY=X", dict(JP_PERF))
        self.assertGreater(len(JP_SECTORS), 0)
        self.assertEqual(len(dict(JP_SECTORS)), len(JP_SECTORS))


class RegionalChinaSymbolsTests(unittest.TestCase):
    def test_symbols(self):
        from regional.china.symbols import CN_IDX, CN_PERF, CN_SECTORS
        self.assertEqual(CN_IDX[0][0], "000001.SS")
        self.assertIn("CNH=X", dict(CN_PERF))
        self.assertGreater(len(CN_SECTORS), 0)
        self.assertEqual(len(dict(CN_SECTORS)), len(CN_SECTORS))


class RegionalEuropeSymbolsTests(unittest.TestCase):
    def test_symbols(self):
        from regional.europe.symbols import EU_IDX, EU_PERF, EU_SECTORS
        self.assertEqual(EU_IDX[0][0], "^STOXX")
        self.assertIn("EURUSD=X", dict(EU_PERF))
        self.assertGreater(len(EU_SECTORS), 0)
        self.assertEqual(len(dict(EU_SECTORS)), len(EU_SECTORS))


class RegionalIntradaySymbolsTests(unittest.TestCase):
    def test_symbols(self):
        from regional.intraday.symbols import G_LIVE
        self.assertEqual(set(G_LIVE), {"jp", "cn", "eu"})
        self.assertEqual(len(G_LIVE["jp"]["sectors"]), 17)
        for spec in G_LIVE.values():
            self.assertTrue(any(r[3] == "fx" for r in spec["rows"]))
            self.assertTrue(all(len(row) == 5 for row in spec["rows"]))


class RegionalIntradayQuotesTests(unittest.TestCase):
    def test_quotes(self):
        from regional.intraday import quotes as q
        from markets.quotes import QUOTES
        from regional.memo import MEMO
        from unittest.mock import patch
        with patch.dict(MEMO, clear=True), patch.object(q, "g_quotes", return_value={}) as quote, \
             patch.object(QUOTES, "get", return_value={"JPY=X": {"price": 125, "prev": 100}}):
            data = q.live_now("jp")
            self.assertEqual(data["JPY=X"]["pct"], 25)
            self.assertIs(q.live_now("jp"), data)
            symbols = quote.call_args.args[0]
            self.assertEqual(len(symbols), len(set(symbols)))
            self.assertNotIn("JPY=X", symbols)


class RegionalIntradayMarketTests(unittest.TestCase):
    def test_market(self):
        from regional.intraday import market as m
        from unittest.mock import patch
        with patch.object(m, "in_session", return_value=True), patch.object(m.time, "time", return_value=1000):
            row = m.live_row("fx", {"at": 880, "price": 2}, 2, "fx")
            self.assertIn("지연 2분", row["name"])
            self.assertTrue(row["live"])
        with patch.object(m, "live_now", return_value={}), patch("builtins.print"):
            result = m.live_market("jp", {"px": {"^N225": [(1, 30000)]}})
            self.assertEqual(result["rows"][0]["value"], "30,000.00")


class RegionalIntradayPerformanceTests(unittest.TestCase):
    def test_performance(self):
        from regional.intraday import performance as p
        from unittest.mock import patch
        quotes = {("NI225", "INDEXNIKKEI"): {"pct": 2}, ("1618", "TYO"): {"pct": 3}}
        ctx = {"px": {k: [(i, 1) for i in range(25)] for k in ("^N225", "1617.T", "1618.T")}}
        with patch.object(p, "live_now", return_value=quotes):
            self.assertEqual(p.live_perf("jp", ctx)["rows"][0]["vals"][:2], [2, 0])
            rows = p.live_sectors("jp", ctx, [("1617.T", "a"), ("1618.T", "b")], "sub")["rows"]
            self.assertEqual([v["sym"] for v in rows], ["1618.T", "1617.T"])


class RegionalIntradayOverviewTests(unittest.TestCase):
    def test_overview(self):
        from regional.intraday import overview as o
        from unittest.mock import patch
        with patch.object(o, "live_market", return_value={"live": True}), patch.object(o, "live_perf", side_effect=RuntimeError), \
             patch.object(o, "live_sectors", return_value={}) as sectors, patch("builtins.print"):
            self.assertEqual(set(o.region_live("jp", {})["panels"]), {"market", "sectors"})
            self.assertEqual(set(o.region_live("eu", {})["panels"]), {"market"})
            self.assertEqual(sectors.call_count, 1)


class RegionalJapanYieldsTests(unittest.TestCase):
    def test_yields(self):
        from regional.japan import yields as y
        from regional.memo import MEMO
        from unittest.mock import patch, Mock
        archive = "Date,1Y\n2025/01/01,1\n2025/01/02,2"
        live = "2025/01/02,3\n2025/01/03,4,5"
        with patch.dict(MEMO, clear=True), patch.object(y, "get", side_effect=[Mock(text=archive), Mock(text=live)]):
            rates = y.jgb()
            self.assertEqual(rates["1년"], [("2025/01/01", 1), ("2025/01/02", 3), ("2025/01/03", 4)])
            self.assertEqual(rates["2년"], [("2025/01/03", 5)])
            self.assertEqual(rates["10년"], [])


class RegionalJapanRatesTests(unittest.TestCase):
    def test_rates(self):
        from regional.japan import rates
        from unittest.mock import patch
        data = {name: [("2025/01/02", v)] for name, v in rates.JGB_COLS.items()}
        with patch.object(rates, "jgb", return_value=data):
            self.assertEqual(rates.jp_curve({})["asof"], "1/2")
            self.assertEqual(len(rates.jp_curve({})["points"]), 7)
            self.assertEqual(rates.jp_rate_rows({})["rows"][-1]["value"], "+8.00%p")


class RegionalEastmoneyTests(unittest.TestCase):
    def test_eastmoney(self):
        from regional import eastmoney as e
        from unittest.mock import patch
        import main
        rows = [{"REPORT_DATE": "2025-02-01", "v": "4"}, {"REPORT_DATE": "2025-01-01", "v": "3"}, {}]
        self.assertEqual(e.em_points(rows, "v"), [("2025-01", 3), ("2025-02", 4)])
        with patch.object(e, "get") as query:
            query.return_value.json.return_value = {"result": {"data": rows}}
            if len(main.app.routes) == 81:
                self.assertEqual(e.em("test"), [])
                query.assert_not_called()
            else:
                self.assertEqual(e.em("test"), rows)
                query.return_value.json.return_value = {}
                with self.assertRaises(RuntimeError):
                    e.em("test")


class RegionalJapanIndicatorsTests(unittest.TestCase):
    def test_indicators(self):
        from regional.japan import indicators as i
        from regional.memo import MEMO
        from unittest.mock import patch
        import main
        with patch.dict(MEMO, clear=True), patch.object(i, "em", return_value=[]) as query, \
             patch.object(i, "fred_series", return_value={"JPNASSETS": [("2025-01-01", 50000)]}), \
             patch.object(i, "jgb", return_value={"10년": [("2025/1/2", 3.5)]}):
            result = i.jp_cards({})
            self.assertEqual([row["value"] for row in result["items"]], ["5조 엔", "3.50%"])
            self.assertEqual(query.call_count, 0 if len(main.app.routes) == 81 else len(i.JP_STATS))


class RegionalChinaIndicatorsTests(unittest.TestCase):
    def test_indicators(self):
        from regional.china import indicators as i
        from regional.memo import MEMO
        from unittest.mock import patch
        import main
        with patch.dict(MEMO, clear=True), patch.object(i, "em", return_value=[{"TRADE_DATE": "2025-01", "LPR1Y": 3, "LPR5Y": 3.5}]) as request:
            values = [row["value"] for row in i.cn_cards({})["items"]]
            if len(main.app.routes) == 81:
                self.assertEqual(values, [])
                request.assert_not_called()
            else:
                self.assertEqual(values, ["3.00%", "3.50%"])


class RegionalChinaYieldsTests(unittest.TestCase):
    def test_yields(self):
        from regional.china import yields as y
        from regional.memo import MEMO
        from unittest.mock import patch
        import main
        rows = [{"SOLAR_DATE": "2025-01-02", y.CN_YIELDS["2년"]: 2}, {"SOLAR_DATE": "2025-01-01", y.CN_YIELDS["2년"]: 1}]
        with patch.dict(MEMO, clear=True), patch.object(y, "em", return_value=rows) as get:
            series = y.cn_yields()
            if len(main.app.routes) == 81:
                self.assertEqual(series, {})
                get.assert_not_called()
            else:
                self.assertEqual(series["2년"], [("2025-01-01", 1), ("2025-01-02", 2)])
                self.assertEqual(series["30년"], [])


class RegionalChinaRatesTests(unittest.TestCase):
    def test_rates(self):
        from regional.china import rates as r
        from regional.china.yields import CN_YIELDS
        from unittest.mock import patch
        import main
        with patch.object(r, "cn_yields", return_value={k: [("2025-01-01", n)] for n, k in enumerate(CN_YIELDS)}) as fetch_rates:
            if len(main.app.routes) == 81:
                self.assertIsNone(r.cn_curve({}))
                self.assertIsNone(r.cn_rate_rows({}))
                fetch_rates.assert_not_called()
            else:
                self.assertEqual(len(r.cn_curve({})["points"]), 4)
                self.assertEqual(r.cn_rate_rows({})["rows"][-1]["value"], "-2.00%p")


class RegionalEuropeEcbTests(unittest.TestCase):
    def test_ecb(self):
        from regional.europe import ecb
        from unittest.mock import patch
        with patch.object(ecb, "get") as query:
            query.return_value.text = "KEY,TIME_PERIOD,OBS_VALUE\nA,2025-01,3.5\nB,2025-02,2\nA,2025-02,x"
            self.assertEqual(ecb.ecb("test", 5), {"A": [("2025-01", 3.5)], "B": [("2025-02", 2)]})
            query.return_value.text = ""
            with self.assertRaises(RuntimeError):
                ecb.ecb("test", 5)


class RegionalEuropeEurostatTests(unittest.TestCase):
    def test_eurostat(self):
        from regional.europe import eurostat as e
        from unittest.mock import patch
        data = {"dimension": {"time": {"category": {"index": {"2024": 0, "2025": 1, "2026": 2}}}}, "value": {"2": 3, "0": 1}}
        with patch.object(e, "get") as query:
            query.return_value.json.return_value = data
            self.assertEqual(e.eurostat("test", ""), [("2024", 1), ("2026", 3)])


class RegionalEurostatOrderTests(unittest.TestCase):
    def test_eurostat_order(self):
        from regional.europe import eurostat as e
        from unittest.mock import patch
        with patch.object(e, "get") as query:
            for index in [{"2025": 1, "2024": 0}, ["2024", "2025"]]:
                query.return_value.json.return_value = {
                    "dimension": {"time": {"category": {"index": index}}}, "value": {"0": 3, "1": 4},
                }
                self.assertEqual(e.eurostat("test", ""), [("2024", 3), ("2025", 4)])


class RegionalEuropeYieldsTests(unittest.TestCase):
    def test_yields(self):
        from regional.europe import yields as y
        from regional.memo import MEMO
        from unittest.mock import patch
        with patch.dict(MEMO, clear=True), patch.object(y, "ecb", return_value={"ID.SR_10Y": [("2025", 2)]}):
            data = y.eu_yields()
            self.assertEqual(data["10년"], [("2025", 2)])
            self.assertEqual(data["2년"], [])


class RegionalEuropeRatesTests(unittest.TestCase):
    def test_rates(self):
        from regional.europe import rates as r
        from unittest.mock import patch
        with patch.object(r, "eu_yields", return_value={k: [("2025-02-02", n)] for n, k in enumerate(r.EU_CURVE)}):
            self.assertEqual(len(r.eu_curve({})["points"]), 6)
            self.assertEqual(r.eu_rate_rows({})["rows"][-1]["value"], "+2.00%p")


class RegionalEuropeIndicatorsTests(unittest.TestCase):
    def test_indicators(self):
        from regional.europe import indicators as i
        from regional.memo import MEMO
        from unittest.mock import patch
        with patch.dict(MEMO, clear=True), patch.object(i, "ecb", side_effect=RuntimeError), \
             patch.object(i, "eurostat", side_effect=[[("2025-02", 5)], [], [("2025Q1", 1.1)]]) as stats, \
             patch.object(i, "fred_series", return_value={"CP0000EZ19M086NEST": [("2024-01", 100), ("2025-01", 103)]}), \
             patch("builtins.print"):
            self.assertEqual([r["value"] for r in i.eu_cards({})["items"]], ["3.0%", "5.0%", "+1.1%"])
            self.assertIn("EA20", stats.call_args.args[1])


class RegionalCryptoSymbolsTests(unittest.TestCase):
    def test_symbols(self):
        from regional.crypto.symbols import COINS, SECTORS
        self.assertEqual(len(dict(COINS)), len(COINS))
        self.assertEqual(len(dict(SECTORS)), len(SECTORS))
        self.assertEqual(dict(COINS)["bitcoin"], "비트코인")
        self.assertIn("layer-1", dict(SECTORS))


class RegionalCryptoSummaryTests(unittest.TestCase):
    def test_summary(self):
        from regional.crypto.summary import crypto_cards
        from regional.memo import MEMO
        import time
        from unittest.mock import patch
        data = {"total_market_cap": {"usd": 1e12}, "market_cap_percentage": {"btc": 50, "eth": 20},
                "total_volume": {"usd": 1e10}}
        points = [(n, n * 1e9) for n in range(1, 41)]
        with patch.dict(MEMO, {"gecko_global": (time.time(), data), "llama_stables": (time.time(), points),
                               "llama_tvl": (time.time(), points)}, clear=True):
            rows = crypto_cards({})["items"]
            self.assertEqual(len(rows), 5)
            self.assertEqual(rows[0]["value"], "1.00조 달러")
            self.assertEqual(rows[-1]["dir"], 1)


class RegionalCryptoMarketCapTests(unittest.TestCase):
    def test_market_cap(self):
        from regional.crypto import market_cap as c
        from regional.memo import MEMO
        from unittest.mock import patch
        with patch.dict(MEMO, clear=True), patch.object(c, "get") as query:
            query.return_value.json.return_value = {"data": {"total_market_cap": {"usd": 1e12}, "total_volume": {"usd": 1e10},
                "market_cap_percentage": {"btc": 50, "eth": 21}, "market_cap_change_percentage_24h_usd": -4}}
            rows = c.market()
            self.assertEqual((rows[0]["dir"], rows[1]["value"]), (-1, "50.0%"))


class RegionalCryptoFlowsTests(unittest.TestCase):
    def test_flows(self):
        from regional.crypto import flows
        from regional.memo import MEMO
        from unittest.mock import patch
        with patch.dict(MEMO, clear=True), patch.object(flows, "get") as query:
            query.return_value.json.return_value = [{"date": i + 1, "tvl": (31 - i) * 1e9} for i in range(31)]
            row = flows.flow("test", "test", "test", lambda d: d["tvl"], "test")[0]
            self.assertEqual((row["dir"], row["spark"][-1], len(row["spark"])), (-1, 1, 11))


class RegionalCryptoPerformanceTests(unittest.TestCase):
    def test_performance(self):
        from regional.crypto import performance as p
        from regional.memo import MEMO
        from unittest.mock import patch
        with patch.dict(MEMO, clear=True), patch.object(p, "get") as query:
            query.return_value.json.return_value = [{"id": "bitcoin", "symbol": "btc", "price_change_percentage_7d_in_currency": 2.356}]
            row = p.crypto_perf({})["rows"][0]
            self.assertEqual(row["sym"], "BTC")
            self.assertEqual(row["vals"], [None, 2.36, None, None])


class RegionalCryptoSectorsTests(unittest.TestCase):
    def test_sectors(self):
        from regional.crypto import sectors as s
        from regional.memo import MEMO
        from unittest.mock import patch
        with patch.dict(MEMO, clear=True), patch.object(s, "get") as query:
            query.return_value.json.return_value = [{"id": name, "market_cap_change_24h": v}
                for (name, _), v in zip(s.SECTORS, (-2, 1, None))]
            self.assertEqual([r["vals"] for r in s.crypto_sectors({})["rows"]], [[1], [-2]])


class RegionalCryptoPercentileTests(unittest.TestCase):
    def test_percentile(self):
        from regional.crypto.percentile import rank
        self.assertIsNone(rank(4, [None] + list(range(29))))
        self.assertEqual(rank(5, range(30)), 20)
        self.assertEqual(rank(5, range(30), invert=True), 80)


class RegionalCryptoDailyTests(unittest.TestCase):
    def test_daily(self):
        from regional.crypto import daily
        from unittest.mock import patch
        with patch.object(daily, "get") as query:
            query.return_value.json.return_value = [[0, 0, 0, 0, "4.5", 0, 0, "120"], []]
            self.assertEqual(daily.binance_daily("A"), [(4.5, 120)])


class RegionalCryptoSentimentTests(unittest.TestCase):
    def test_sentiment(self):
        from regional.crypto.sentiment import crypto_sentiment
        from regional.memo import MEMO
        from regional.http import HTTP
        from unittest.mock import patch, Mock
        def get(url, **options):
            if "klines" not in url:
                raise OSError()
            response = Mock()
            response.json.return_value = [[0, 0, 0, 0, 100, 0, 0, 1000]] * 200
            return response
        with patch.dict(MEMO, clear=True), patch.object(HTTP, "get", side_effect=get), patch("builtins.print"):
            parts = crypto_sentiment()
            self.assertEqual([r["score"] for r in parts], [100, 100, 0, 0])


class RegionalCryptoPricesTests(unittest.TestCase):
    def test_prices(self):
        from regional.crypto.prices import momentum, volume, volatility, year
        prices = [100] * 250
        self.assertEqual(momentum(prices), 100)
        self.assertEqual(volume(prices, [1] * 250), 100)
        self.assertEqual(volatility(prices), 0)
        self.assertEqual(year(list(range(400)))[0], 35)


class RegionalCryptoConcentrationTests(unittest.TestCase):
    def test_concentration(self):
        from regional.crypto import concentration as c
        from unittest.mock import patch
        with patch.object(c, "binance_daily", side_effect=[[(3, 1)] * n for n in (60, 62, 63, 65)]) as prices:
            self.assertEqual(c.crowding([5] * 120), 0)
            self.assertEqual(prices.call_count, 4)


class RegionalCryptoFundingScoreTests(unittest.TestCase):
    def test_funding_score(self):
        from regional.crypto import funding_score as f
        from unittest.mock import patch
        with patch.object(f, "get") as query:
            query.return_value.json.return_value = [{"fundingRate": n} for n in range(50)]
            self.assertEqual(f.funding(), 100)
            query.return_value.json.return_value.pop()
            self.assertIsNone(f.funding())


class RegionalCryptoImpliedTests(unittest.TestCase):
    def test_implied(self):
        from regional.crypto import implied as i
        from unittest.mock import patch
        with patch.object(i, "get") as query:
            query.return_value.json.return_value = {"result": {"data": [[0, 0, 0, 0, v] for v in range(40)]}}
            self.assertEqual(i.implied(), 0)


class RegionalCryptoStablecoinsTests(unittest.TestCase):
    def test_stablecoins(self):
        from regional.crypto import stablecoins as s
        from regional.memo import MEMO
        from unittest.mock import patch
        import time
        with patch.dict(MEMO, {"llama_stables": (time.time(), [(n, 1) for n in range(60)])}, clear=True), patch.object(s, "get") as query:
            self.assertEqual(s.stable(), 100)
            query.assert_not_called()


class RegionalCryptoGaugeTests(unittest.TestCase):
    def test_gauge(self):
        from regional.crypto import gauge as g
        from regional.memo import MEMO
        from unittest.mock import patch
        with patch.dict(MEMO, clear=True), patch.object(g.FEARGREED, "get", return_value={"crypto": {"score": 38}}), \
             patch.object(g, "crypto_sentiment", side_effect=RuntimeError), patch("builtins.print"):
            row = g.crypto_gauge({})["groups"][0]
            self.assertEqual((row["score"], row["parts"], row["foot"]), (38, [], ""))


class RegionalCryptoDerivativesTests(unittest.TestCase):
    def test_derivatives(self):
        from regional.crypto.derivatives import crypto_deriv
        from regional.memo import MEMO
        from regional.http import HTTP
        from unittest.mock import Mock, patch
        def answer(url, **kw):
            if "premiumIndex" not in url:
                raise ValueError()
            response = Mock()
            response.json.return_value = {"lastFundingRate": "0.0001"}
            return response
        with patch.dict(MEMO, clear=True), patch.object(HTTP, "get", side_effect=answer), patch("builtins.print"):
            rows = crypto_deriv({})["rows"]
            self.assertEqual([r["value"] for r in rows], ["0.0100%", "0.0100%"])


class RegionalCryptoFuturesTests(unittest.TestCase):
    def test_futures(self):
        from regional.crypto import futures as f
        from unittest.mock import patch
        with patch.object(f, "get") as query:
            query.return_value.json.side_effect = [
                {"lastFundingRate": "-0.0002"},
                [{"sumOpenInterestValue": 100}, {"sumOpenInterestValue": 150}],
                [{"longShortRatio": "1.23", "longAccount": "0.55"}]]
            self.assertEqual(f.funding("A", "A")[0]["cls"], "down")
            self.assertEqual(f.interest("A", "A")[0]["chg"], "+50.0%")
            self.assertEqual(f.ratio("A", "A")[0]["value"], "1.23")


class RegionalCryptoDvolTests(unittest.TestCase):
    def test_dvol(self):
        from regional.crypto import dvol as d
        from regional.memo import MEMO
        from unittest.mock import patch
        with patch.dict(MEMO, clear=True), patch.object(d, "get") as query:
            query.return_value.json.return_value = {"result": {"data": [[0, 0, 0, 0, 43], [0, 0, 0, 0, 45.5]]}}
            row = d.dvol("BTC", "BTC", 1000)[0]
            self.assertEqual((row["value"], row["chg"]), ("45.5", "+2.5"))
            d.dvol("BTC", "BTC", 1001)
            query.assert_called_once()


class RegionalCryptoNetworkTests(unittest.TestCase):
    def test_network(self):
        from regional.crypto.network import crypto_premium
        from regional.memo import MEMO
        from regional.http import HTTP
        from unittest.mock import Mock, patch
        def answer(url, **kw):
            if "mempool" not in url:
                raise ValueError()
            response = Mock()
            response.json.return_value = {"fastestFee": 4, "hourFee": 1}
            return response
        with patch.dict(MEMO, clear=True), patch.object(HTTP, "get", side_effect=answer), patch("builtins.print"):
            self.assertEqual(crypto_premium({})["rows"][0]["value"], "4 sat/vB")


class RegionalCryptoPremiumTests(unittest.TestCase):
    def test_premium(self):
        from regional.crypto import premium as p
        from unittest.mock import patch
        up = [{"market": "KRW-BTC", "trade_price": 11000}, {"market": "KRW-USDT", "trade_price": 1000}]
        with patch.object(p, "get") as send:
            send.return_value.json.side_effect = [up, {"price": 11}, {"price": 10}, up, {"price": 11}, RuntimeError()]
            ctx = {"px": {"KRW=X": [(1, 1000)]}}
            self.assertEqual([r["value"] for r in p.premium(ctx)], ["+10.00%", "0.00%", "+10.000%"])
            self.assertEqual([r["value"] for r in p.premium(ctx)], ["0.00%", "0.00%"])


class RegionalCryptoHashrateTests(unittest.TestCase):
    def test_hashrate(self):
        from regional.crypto import hashrate as h
        from regional.memo import MEMO
        from unittest.mock import patch
        with patch.dict(MEMO, clear=True), patch.object(h, "get") as query:
            query.return_value.json.return_value = {"values": [{"y": 1e6}] * 30 + [{"y": 2e6}]}
            row = h.hashrate()[0]
            self.assertEqual((row["value"], row["chg"]), ("2 EH/s", "+100.0%"))


class RegionalCryptoFeesTests(unittest.TestCase):
    def test_fees(self):
        from regional.crypto import fees
        from unittest.mock import patch
        with patch.object(fees, "get") as query:
            query.return_value.json.return_value = {"fastestFee": 9, "hourFee": 4}
            self.assertEqual(fees.fees()[0]["chg"], "느리게 4")


class RegionalCryptoEtfTests(unittest.TestCase):
    def test_etf(self):
        from regional.crypto import etf
        from regional.memo import MEMO
        from unittest.mock import patch
        import main
        with patch.dict(MEMO, clear=True), patch.object(etf, "get") as query:
            query.return_value.content = b'<table class="etf"><tr><td>1 Mar 2025</td><td>1</td><td>(12.3)</td></tr>' \
                b'<tr><td>2 Mar 2025</td><td>-</td><td>0</td></tr></table>'
            rows = etf.crypto_etf({})["rows"]
            if len(main.app.routes) == 81:
                self.assertFalse(rows)
                query.assert_not_called()
            else:
                self.assertEqual(rows, [{"name": "03/01", "vals": [-12.3]}])


class RegionalWeekTests(unittest.TestCase):
    def test_week(self):
        from regional import week as w
        from datetime import datetime, timedelta
        from unittest.mock import patch
        now = datetime(2025, 1, 1, 13, tzinfo=w.KST)
        def entry(impact, country, hours):
            return {"impact": impact, "country": country, "title": "test", "date": (now + timedelta(hours=hours)).isoformat()}
        events = [entry("Holiday", "GBP", 8), entry("High", "EUR", -1), entry("High", "EUR", -13),
                  entry("High", "USD", 3), entry("Low", "CHF", 1), entry("High", "GBP", 193)]
        with patch.object(w, "ff_events", return_value=events), patch.object(w, "datetime", wraps=datetime) as clock:
            clock.now.return_value = now
            rows = w.week_panel("eu")["rows"]
            self.assertEqual(len(rows), 2)
            self.assertTrue(rows[0]["name"].startswith("✓"))
            self.assertEqual(rows[1]["value"], "휴장")


class RegionalAuctionsTests(unittest.TestCase):
    def test_auctions(self):
        from regional import auctions as a
        from unittest.mock import patch
        from regional.memo import MEMO
        done = {"auctionDate": "2025-01-01", "securityType": "Bill", "term": "13-Week",
                "bidToCoverRatio": "2.7", "highDiscountRate": "4.2"}
        soon = {"offeringAmount": 5e9, "reopening": "Yes", "term": "2-Year", "auctionDate": "2025-02-01"}
        with patch.dict(MEMO, clear=True), patch.object(a, "get") as query:
            query.return_value.json.side_effect = [[{}, dict(done, term="8-Week")] + [done] * 20, [soon]]
            rows = a.us_auctions({})["rows"]
            self.assertEqual(len(rows), 15)
            self.assertEqual(rows[0]["value"], "$5B")
            self.assertIn("2년", rows[0]["name"])
            self.assertEqual((rows[1]["value"], rows[1]["cls"]), ("4.200%", "up"))


class RegionalCatalogTests(unittest.TestCase):
    def test_catalog(self):
        from regional.catalog import REGIONS
        import main
        self.assertEqual(list(REGIONS), ["us", "kr", "jp", "cn", "eu", "crypto"])
        def ids(region):
            return [panel[0] for panel in REGIONS[region]["panels"]]
        for name in REGIONS:
            self.assertEqual(len(ids(name)), len(set(ids(name))))
            self.assertTrue(all(callable(p[-1]) for p in REGIONS[name]["panels"]))
        self.assertEqual(ids("us"), ["auctions", "week"])
        live = len(main.app.routes) == 86
        self.assertEqual("etf" in ids("crypto"), live)
        self.assertEqual("curve" in ids("cn"), live)
        self.assertEqual("cards" in ids("cn"), live)


class RegionalAssemblyTests(unittest.TestCase):
    def test_assembly(self):
        from regional import assembly as a
        from unittest.mock import patch
        def failed(ctx):
            raise RuntimeError("sample")
        def ok(ctx):
            return {"kind": "rows", "rows": []}
        spec = {"symbols": ["X"], "name": "test", "note": "", "panels": [("a", "A", 1, failed), ("b", "B", 2, ok)]}
        with patch.dict(a.REGIONS, test=spec), patch.dict(a.LAST_CTX), patch.object(a, "closes", return_value={"X": []}), patch("builtins.print"):
            panels = a.build("test")["panels"]
            self.assertEqual([row["kind"] for row in panels], ["error", "rows"])
            self.assertEqual(a.LAST_CTX["test"], {"px": {"X": []}})
            spec["panels"].pop()
            with self.assertRaises(RuntimeError):
                a.build("test")


class RegionalSnapshotsTests(unittest.TestCase):
    def test_snapshots(self):
        from regional import snapshots as s
        from unittest.mock import patch
        with patch.dict(s.CACHES, clear=True), patch.object(s, "Cache") as cache:
            cache.return_value.get.return_value = {"name": "sample"}
            self.assertEqual(s.snapshot("jp")[0], {"name": "sample"})
            s.snapshot("jp")
            s.snapshot("kr")
            self.assertEqual(cache.call_count, 2)
            self.assertEqual(set(s.CACHES), {"jp", "kr"})


class RegionalLiveTests(unittest.TestCase):
    def test_live(self):
        from regional import live as l
        from unittest.mock import patch, Mock
        for name, active, ttl in [("kr", True, 3), ("jp", True, 5), ("eu", False, 30)]:
            request = Mock(return_value={"open": active})
            with patch.dict(l.LIVE, clear=False), patch.dict(l.LAST_CTX, {name: {}}), \
                 patch.dict(l.LIVE_FN, {name: request}), patch.object(l.time, "time", return_value=500) as now:
                l.LIVE.pop(name, None)
                l.live_data(name, None)
                now.return_value = 500 + ttl - 0.01
                l.live_data(name, None)
                request.assert_called_once()
                now.return_value = 500 + ttl
                l.live_data(name, None)
                self.assertEqual(request.call_count, 2)


class RegionalRoutesTests(unittest.TestCase):
    def test_routes(self):
        from fastapi import HTTPException
        from unittest.mock import Mock, patch
        import regions
        for fn in (regions.get_region_live, regions.get_region):
            with self.assertRaises(HTTPException) as error:
                fn("invalid")
            self.assertEqual(error.exception.status_code, 404)
        with patch.object(regions, "snapshot", return_value=(None, Mock(error="failed"))):
            with self.assertRaises(HTTPException) as error:
                regions.get_region("jp")
            self.assertEqual(error.exception.status_code, 503)


class ScheduleFeedTests(unittest.TestCase):
    def test_regional_calendar_refresh_and_outage(self):
        from unittest.mock import Mock, patch
        from regional import memo, week
        first, second = Mock(), Mock()
        first.json.return_value = [{"title": "first"}]
        second.json.return_value = [{"title": "second"}]
        with patch.dict(memo.MEMO, {}, clear=True), patch.object(memo, "time") as clock, \
                patch.object(week, "get", side_effect=[TimeoutError, first, TimeoutError, second]) as read:
            clock.time.return_value = 100
            with self.assertRaises(TimeoutError):
                week.ff_events()
            self.assertEqual(week.ff_events(), first.json.return_value)
            clock.time.return_value = 1899
            self.assertEqual(week.ff_events(), first.json.return_value)
            self.assertEqual(read.call_count, 2)
            clock.time.return_value = 1900
            self.assertEqual(week.ff_events(), first.json.return_value)
            self.assertEqual(week.ff_events(), second.json.return_value)
            self.assertEqual(read.call_count, 4)

    def test_global_calendar_shape(self):
        from unittest.mock import patch
        from events.routes import CALENDAR, get_calendar
        events = [{"title": "A"}]
        with patch.object(CALENDAR, "get", side_effect=[None, events]):
            self.assertEqual(get_calendar(), {"events": []})
            self.assertEqual(get_calendar(), {"events": events})
