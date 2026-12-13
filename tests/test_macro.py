import unittest


class MacroFredTests(unittest.TestCase):
    def test_fred(self):
        from macro import fred
        from unittest.mock import patch
        import io, zipfile
        sample = "DATE,A,B\n2026-01-02,3,.\n2026-01-03,,5\n"
        expected = {"A": [("2026-01-02", 3.0)], "B": [("2026-01-03", 5.0)]}
        with patch.object(fred.requests, "get") as send:
            res = send.return_value
            res.content, res.text, res.headers = sample.encode(), sample, {}
            self.assertEqual(fred.fred_series(["A", "B"], "2026-01-01"), expected)
            self.assertIn("cosd=2026-01-01,2026-01-01", send.call_args.args[0])
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w") as z:
                z.writestr("sample.csv", sample)
            res.content = buf.getvalue()
            self.assertEqual(fred.fred_series(["A", "B"]), expected)
            res.content, res.text = b"<html>", "<html>Maintenance</html>"
            with self.assertRaises(fred.FredDown):
                fred.fred_series(["A"])


class MacroObservationsTests(unittest.TestCase):
    def test_observations(self):
        from macro.observations import _transform
        obs = [("2025-01-01", 100), ("2025-03-01", 125), ("2026-01-01", 150)]
        self.assertEqual(_transform(obs, "yoy"), [("2026-01-01", 50.0)])
        self.assertEqual(_transform(obs, "mom")[-1][1], 20)
        self.assertEqual(_transform(obs, "diff")[0][1], 25)
        self.assertEqual(_transform([], "mom"), [])


class MacroIndicatorsTests(unittest.TestCase):
    def test_indicators(self):
        from macro import indicators as i
        from unittest.mock import patch
        g = [("g", "group", [("A", "example", "raw", "X", 1, 10)])]
        data = {"A": [("2026-01-01", 10), ("2026-04-01", 25)], "DFEDTARL": [("t", 3)],
                "DFEDTARU": [("t", 3.25)], "DFF": [], "BAMLH0A0HYM2": []}
        with patch.object(i, "INDICATOR_GROUPS", g), patch.object(i, "fred_series", return_value=data):
            result = i.load_indicators()
            self.assertEqual(result["target"], [3, 3.25])
            card = result["groups"][0]["cards"][0]
            self.assertEqual((card["freq"], card["spark"]), ("q", [1, 2.5]))
            data["A"] = []
            with self.assertRaises(RuntimeError):
                i.load_indicators()


class MacroMeetingsTests(unittest.TestCase):
    def test_meetings(self):
        from macro import meetings as m
        from unittest.mock import patch
        items = "".join(f'<div class="fomc-meeting"><span class="fomc-meeting__month">Apr/May</span><span class="fomc-meeting__date">30-{d}</span></div>' for d in range(1, 9))
        with patch.object(m.requests, "get") as get:
            get.return_value.text = f'<div class="panel panel-default"><h2 class="panel-heading">2027</h2>{items}</div>'
            dates = m.load_fomc_dates()
            if len(m.FOMC_FALLBACK) == 2:
                self.assertEqual(dates, [f"2027-05-0{d}" for d in range(1, 9)])
                get.assert_called_once()
            else:
                self.assertEqual(dates, m.FOMC_FALLBACK)
                get.assert_not_called()


class MacroRateOddsTests(unittest.TestCase):
    def test_rate_odds(self):
        from macro.rate_odds import _odds, _range_odds
        self.assertEqual(_odds(-0.25), [{"label": "25bp 인하", "pct": 100}])
        self.assertEqual(_odds(0)[0]["pct"], 100)
        path = [{"before": 4, "after": 4.125}, {"before": 4.125, "after": 4}]
        _range_odds(path, 4)
        self.assertEqual([row["pct"] for row in path[1]["ranges"]], [25, 50, 25])
        self.assertEqual(path[1]["ranges"][1]["lo"], 4)


class MacroFuturesTests(unittest.TestCase):
    def test_futures(self):
        from macro import futures as f, contract_months, implied_rates
        from unittest.mock import patch
        from datetime import datetime, timezone
        self.assertEqual(contract_months._next_month(2026, 12), (2027, 1))
        with patch.object(f, "datetime") as clock, patch.object(f.FOMC_DATES, "get", return_value=["2026-12-10"]), \
             patch.object(implied_rates, "yahoo_spark", side_effect=lambda syms, *_: {s: {"close": [96]} for s in syms}):
            clock.now.return_value = datetime(2026, 12, 2, tzinfo=timezone.utc)
            data = f.load_fomc()
            self.assertEqual(data["base"], [4.0, 4.25])
            self.assertEqual(data["path"][0]["odds"], [{"label": "동결", "pct": 100}])


class MacroGaugesTests(unittest.TestCase):
    def test_gauges(self):
        from macro import gauges as g
        from unittest.mock import patch
        prices = {s: {"close": [100] * 60 + [101]} for s in g.GAUGE_SYMBOLS}
        with patch.object(g, "yahoo_spark", return_value=prices):
            data = g.load_gauges()
            self.assertEqual(data["ret"]["SPY"]["d1"], 1)
            self.assertEqual(data["spark"]["tech"], [1] * 60)
            prices["SPY"]["close"].pop()
            with self.assertRaises(RuntimeError):
                g.load_gauges()


class MacroAssetsTests(unittest.TestCase):
    def test_assets(self):
        from macro import assets as a
        from unittest.mock import patch
        from datetime import datetime, timezone
        year = datetime.now(timezone.utc).year
        ts = [datetime(year - 1, 12, 30, tzinfo=timezone.utc).timestamp()] + [datetime(year, 1, 2, tzinfo=timezone.utc).timestamp()] * 24
        data = {"X": {"close": [80] + [100] * 24, "timestamp": ts}, "V": {"close": [15, 14], "timestamp": ts}}
        with patch.object(a, "ASSET_CLASSES", [("X", "test")]), patch.object(a, "VOL_GAUGES", [("V", "v", "n")]), \
             patch.object(a, "yahoo_spark", return_value=data):
            result = a.load_assets()
            self.assertEqual(result["assets"][0]["ytd"], 25)
            self.assertEqual(result["vol"][0]["chg"], -1)


class MacroCurveTests(unittest.TestCase):
    def test_curve(self):
        from macro import curve as c
        from unittest.mock import patch
        data = {key: [(str(i), i) for i in range(23)] for key in [name for name, _ in c.CURVE_POINTS] + ["T10Y2Y", "T10Y3M"]}
        with patch.object(c, "fred_series", return_value=data):
            point = c.load_curve()["points"][0]
            self.assertEqual((point["now"], point["month"]), (22, 1))
            data["DGS10"].pop()
            with self.assertRaises(RuntimeError):
                c.load_curve()


class MacroLiquidityTests(unittest.TestCase):
    def test_liquidity(self):
        from macro import liquidity as m
        from unittest.mock import patch
        data = {key: [(f"2026-01-{day:02d}", value) for day in range(1, 15)] for key, value in [("WALCL", 5000000), ("WTREGEN", 1000000), ("WRESBAL", 2000000)]}
        data["RRPONTSYD"] = [("2025-12-30", 500), ("2026-01-15", 1000)]
        with patch.object(m, "fred_series", return_value=data):
            out = m.load_liquidity()
            self.assertEqual((out["net"], out["chg13"]), (3.5, 0))
            self.assertEqual(len(out["spark"]), 14)


class MacroSentimentTests(unittest.TestCase):
    def test_sentiment(self):
        from macro import sentiment as s
        from unittest.mock import patch
        with patch.object(s.requests, "get") as get, patch("builtins.print"):
            get.return_value.json.return_value = {"data": [{"value": "38", "value_classification": "Fear"}]}
            out = s.load_feargreed()
            self.assertIsNone(out["stock"])
            self.assertEqual((out["crypto"]["rating"], out["crypto"]["score"], out["crypto"]["week"]), ("fear", 38, None))


class MacroRecessionTests(unittest.TestCase):
    def test_recession(self):
        from macro import recession as r
        from unittest.mock import patch
        signals = [("a", "A", "", "", 3, 5, "up"), ("b", "B", "", "", 2, 1, "down"), ("c", "C", "", "", 20, 40, "claims")]
        data = {"a": [("x", 5)], "b": [("x", 2)], "c": [("x", 100), ("y", 110)]}
        with patch.object(r, "RECESSION_SIGNS", signals), patch.object(r, "fred_series", return_value=data):
            self.assertEqual([x["state"] for x in r.load_recession()], ["alert", "warn", "ok"])


class MacroDiagnosisTests(unittest.TestCase):
    def test_diagnosis(self):
        from macro.diagnosis import _diagnose
        from macro.grades import _grade
        self.assertEqual(_grade(3, [1, 2, 3, 4]), 4)
        self.assertIsNone(_diagnose(None, None, None, None, "d1"))
        breadth = {"total": 4, "adv": 3, "dec": 1, "above20": 25}
        for period, label in [("d1", "강세"), ("d20", "약세")]:
            row = _diagnose(None, None, breadth, None, period)
            self.assertEqual(row["label"], label)
            self.assertEqual(len(row["parts"]), 1)


class MacroHistoryTests(unittest.TestCase):
    def test_history(self):
        from macro import history as h
        from pathlib import Path
        from unittest.mock import patch
        import tempfile
        score = {"d1": None, "d20": None}
        gauges = {"asof": "2026-01-01", "ret": {}}
        breadth = {"adv": 1, "dec": 1, "above20": 50}
        fomc = {"path": [{"date": "2026-02-03", "before": 3.5, "after": 3.25}]}
        with tempfile.TemporaryDirectory() as temp, patch.object(h, "SCORE_FILE", str(Path(temp, "scores.csv"))):
            h.record_score(score, gauges, breadth, fomc, {})
            self.assertEqual(h.score_history(), [])
            for value in [2, 4]:
                for period in score:
                    score[period] = {"total": value, "label": "중립", "parts": [{"key": str(i), "score": i} for i in range(6)]}
                h.record_score(score, gauges, breadth, fomc, {})
            self.assertEqual(h.score_history(), [{"date": gauges["asof"], "d1": 4, "d20": 4}])


class BreadthTests(unittest.TestCase):
    def test_missing_prices(self):
        from macro.breadth import market_breadth
        self.assertIsNone(market_breadth([]))
        rows = [{"d1": 1, "d20": None}, {"d1": 0, "d20": 2}, {"d1": None, "d20": -2}]
        self.assertEqual(market_breadth(rows), {"adv": 1, "dec": 0, "total": 2, "above20": 50.0})


class MacroRoutesTests(unittest.TestCase):
    def test_routes(self):
        from macro import routes as r
        from contextlib import ExitStack
        from unittest.mock import patch
        with ExitStack() as stack:
            for cache in (r.INDICATOR, r.FOMC, r.GAUGES, r.MAP, r.CURVE, r.LIQUIDITY, r.RECESSION, r.FEARGREED, r.ASSETS, r.SECTOR):
                stack.enter_context(patch.object(cache, "get", return_value=None))
            stack.enter_context(patch.object(r.CURVE, "stale", return_value={"error": "example"}))
            data = r.get_macro()
            self.assertIsNone(data["score"]["d1"])
            self.assertEqual(data["stale"]["curve"]["error"], "example")
            self.assertEqual(r.get_feargreed(), {"stock": None, "crypto": None})


class MacroDailyTests(unittest.TestCase):
    def test_daily(self):
        from macro import daily as d
        from unittest.mock import Mock, patch
        stop = Mock()
        with patch.object(d, "get_macro") as record, patch.object(d, "datetime") as dt:
            dt.now.return_value.hour = 22
            dt.now.return_value.weekday.return_value = 4
            stop.wait.side_effect = [False, True]
            d._record_daily(stop)
            record.assert_called_once_with()
            stop.wait.assert_called_with(1800)
            dt.now.return_value.weekday.return_value = 5
            stop.wait.side_effect = [False, True]
            d._record_daily(stop)
            self.assertEqual(record.call_count, 1)


class MacroContractMonthsTests(unittest.TestCase):
    def test_contract_months(self):
        from macro.contract_months import MONTH_CODE, _next_month
        self.assertEqual(len(set(MONTH_CODE)),12)
        self.assertEqual(_next_month(2026,11),(2026,12))
        self.assertEqual(_next_month(2026,12),(2027,1))


class MacroImpliedRatesTests(unittest.TestCase):
    def test_implied_rates(self):
        from macro import implied_rates as m
        from unittest.mock import patch
        with patch.object(m,"yahoo_spark",return_value={"ZQZ26.CBT":{"close":[96,None]},"ZQG27.CBT":{"close":[95,97]}}) as request:
            self.assertEqual(m.monthly_rates("2026-12-01",["2027-01-12"]),{(2026,12):4,(2027,2):3})
            request.assert_called_once_with(["ZQZ26.CBT","ZQF27.CBT","ZQG27.CBT"],"5d","1d")


class MacroRatePathTests(unittest.TestCase):
    def test_rate_path(self):
        from macro import rate_path as m
        from unittest.mock import patch
        meetings=["2027-01-10","2027-02-10"]
        implied={(2027,1):4,(2027,2):3.75,(2027,3):3.5}
        with patch.object(m.INDICATOR,"get",return_value={"effr":4}) as read:
            path=m.meeting_path(meetings,implied)
            self.assertEqual([(p["before"],p["after"]) for p in path],[(4,4),(4,3.5)])
            read.assert_called_once_with()
            read.reset_mock()
            m.meeting_path(meetings,{**implied,(2026,12):4})
            read.assert_not_called()
            with self.assertRaises(RuntimeError):
                m.meeting_path(["2027-01-31"],{(2027,1):4})
            with self.assertRaises(RuntimeError):
                m.meeting_path(meetings,{})


class MacroForecastSummaryTests(unittest.TestCase):
    def test_forecast_summary(self):
        from macro.forecast_summary import summarize_path
        path=[{"date":"2027-03-10","before":4.000001,"after":4.000001},{"date":"2027-05-01","before":4.000001,"after":3.750001}]
        row=summarize_path(path)
        self.assertEqual(row["base"],[4.0,4.25])
        self.assertEqual(row["path"][0]["odds"],[{"label":"동결","pct":100}])
        self.assertEqual(row["path"][1]["ranges"],[{"lo":3.75,"hi":4.0,"pct":100.0}])
        self.assertEqual(row["path"][1]["after"],3.75)


class MacroGradesTests(unittest.TestCase):
    def test_grades(self):
        from macro.grades import _grade, scaled
        self.assertEqual([_grade(v,[-3,-1,1,3]) for v in (-4,-3,-1,1,3)],[1,2,3,4,5])
        self.assertEqual(scaled(1/3,-3,0,3),[-1,0,1])


class MacroScoreRateTests(unittest.TestCase):
    def test_score_rate(self):
        from macro.score_rate import rate_score

        path=[{"before":4,"after":v} for v in [4,4,4,3.5,5]]
        row=rate_score({"path":path})
        self.assertEqual(row[:3],("rate","금리 전망",5))
        self.assertIn("50bp",row[3])
        self.assertEqual(rate_score({"path":[{"before":4,"after":4.5}]})[2],1)


class MacroScoreTechTests(unittest.TestCase):
    def test_score_tech(self):
        from macro.score_tech import tech_score

        self.assertEqual(tech_score({"QQQ":5,"SPXT":2},1)[2],4)
        self.assertIn("크지",tech_score({"QQQ":5,"SPXT":2},1)[3])
        self.assertEqual(tech_score({"QQQ":5,"SPXT":2},1/3)[2],5)


class MacroScoreConsumerTests(unittest.TestCase):
    def test_score_consumer(self):
        from macro.score_consumer import consumer_score

        for d,expected in [(3,5),(-4,1),(0,3)]:
            self.assertEqual(consumer_score({"XLY":d,"XLP":0},1)[2],expected)


class MacroScoreBreadthTests(unittest.TestCase):
    def test_score_breadth(self):
        from macro.score_breadth import breadth_score

        b={"above20":70,"adv":0,"dec":0,"total":0}
        self.assertEqual(breadth_score(b,"d20")[2],5)
        self.assertEqual(breadth_score(b,"d1")[2],1)


class MacroScoreCreditTests(unittest.TestCase):
    def test_score_credit(self):
        from macro.score_credit import credit_score

        r={"HYG":0.5,"IEF":0}
        self.assertNotIn("스프레드",credit_score(r,None,1)[3])
        self.assertIn("0.00%",credit_score(r,{"hy_spread":0},1)[3])
        self.assertEqual(credit_score(r,None,1)[2],4)


class MacroScoreWorldTests(unittest.TestCase):
    def test_score_world(self):
        from macro.score_world import world_score

        r={"EFA":1,"EEM":5,"SPY":4}
        self.assertEqual(world_score(r,1)[2],5)
        self.assertIn("비슷",world_score(r,1)[3])
        self.assertIn("미국이",world_score(r,1/3)[3])


class MacroScoreSummaryTests(unittest.TestCase):
    def test_score_summary(self):
        from macro.score_summary import summarize_scores
        self.assertIsNone(summarize_scores([]))
        for score,label in [(2,"약세"),(3,"중립"),(4,"강세")]:
            row=summarize_scores([("a","A",score,"x"),("b","B",3,"y")])
            self.assertEqual(row["label"],label)
            self.assertEqual([v["key"] for v in row["parts"]],["a","b"])
