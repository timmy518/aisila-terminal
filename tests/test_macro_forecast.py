import unittest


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
