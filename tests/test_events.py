import unittest


class EventsTitlesTests(unittest.TestCase):
    def test_titles(self):
        from events.titles import _cal_title
        self.assertEqual(_cal_title("Unemployment Rate"), "실업률")
        self.assertEqual(_cal_title("Unemployment Rate y/y"), "실업률 전년비")
        self.assertEqual(_cal_title("Other q/q"), "Other q/q")


class EventsWeeklyTests(unittest.TestCase):
    def test_weekly(self):
        from events import weekly
        from unittest.mock import patch
        rows = [{"country": c, "impact": level, "date": f"2026-01-0{d}T10:00:00+00:00", "title": "Unemployment Rate"} for c, level, d in
                [("USD", "High", 2), ("USD", "Low", 3), ("USD", "Holiday", 1), ("EUR", "Medium", 4)]]
        with patch.object(weekly.requests, "get") as get:
            get.return_value.json.return_value = rows
            self.assertEqual([row["impact"] for row in weekly.load_calendar()], ["Holiday", "High"])


class EventsNasdaqTests(unittest.TestCase):
    def test_nasdaq(self):
        from events import nasdaq
        from unittest.mock import patch
        with patch.object(nasdaq.SESSION, "get") as get:
            get.return_value.json.return_value = {"data": None}
            self.assertEqual(nasdaq._nasdaq("earnings"), {})
            self.assertTrue(get.call_args.args[0].endswith("/calendar/earnings"))
            self.assertEqual(get.call_args.kwargs["timeout"], 15)


class EventsEconomyTests(unittest.TestCase):
    def test_economy(self):
        from events import economy as e
        from datetime import date
        from unittest.mock import patch
        rows = [dict(country="United States", eventName="Fed Chair Q&A", gmt="15:00", actual=v) for v in ["1", "1", "&nbsp;2 "]]
        with patch.object(e, "_nasdaq", return_value={"rows": rows}) as req:
            row, = e._econ_day(date(2026, 1, 31))
            req.assert_called_once_with("economicevents?date=2026-02-01")
            self.assertEqual((row["actual"], row["level"], row["date"]), ("1 / 2", 3, "2026-01-31"))


class EventsEarningsTests(unittest.TestCase):
    def test_earnings(self):
        from datetime import date
        from events import earnings as e
        from unittest.mock import patch
        rows = [dict(marketCap=f"${n:,}", symbol=str(n), time="time-pre-market") for n in [1, 10**10, 10**11]]
        with patch.object(e, "_nasdaq", return_value={"rows": rows}):
            data = e._earn_day(date(2026, 1, 1))
            self.assertEqual([r["cap"] for r in data], [10**11, 10**10])
            self.assertEqual(data[0]["time"], "장전")


class EventsWatchlistTests(unittest.TestCase):
    def test_watchlist(self):
        from events import watchlist as w
        from unittest.mock import patch
        etf = next(iter(w.WATCH_ETFS))
        with patch.object(w.CONSTITUENTS, "get", return_value=[{"sym": "BRK-B", "name": "A"}, {"sym": etf, "name": "B"}]):
            out = w._div_watched()
            self.assertEqual((out["BRKB"], out[etf]), ("A", "B"))
            self.assertTrue(set(w.WATCH_ETFS).issubset(out))


class EventsDatesTests(unittest.TestCase):
    def test_dates(self):
        from events.dates import _cal_us_date, _iso_day
        self.assertEqual(_cal_us_date("02/29/2024"), "2024-02-29")
        with self.assertRaises(ValueError):
            _cal_us_date("02/29/2025")
        self.assertEqual(_iso_day("2026-01-02"), "2026-01-02")
        self.assertEqual(_iso_day("1/2/26"), "")


class EventsRefreshTests(unittest.TestCase):
    def test_refresh(self):
        from events import refresh as r
        from datetime import datetime, timezone, date
        from contextlib import ExitStack
        from unittest.mock import patch
        with ExitStack() as stack:
            stack.enter_context(patch.dict(r.CAL, econ={}, earn={}, div={}, busy=True))
            clock = stack.enter_context(patch.object(r, "datetime"))
            clock.now.return_value = datetime(2026, 1, 30, tzinfo=timezone.utc)
            for fn in ("_earn_day", "_div_day", "_econ_day", "_splits", "_refresh_extra"):
                stack.enter_context(patch.object(r, fn, return_value=[]))
            r._refresh_calendar()
            self.assertFalse(r.CAL["busy"])
            self.assertTrue(all(d.weekday() < 5 for d in r.CAL["earn"]))
            self.assertIn(date(2026, 2, 2), r.CAL["econ"])
            self.assertIn(date(2026, 1, 1), r.CAL["div"])


class EventsServiceTests(unittest.TestCase):
    def test_service(self):
        from events import service as s
        from unittest.mock import patch
        with patch.dict(s.CAL, busy=True, ts=0, econ={2: ["b"], 1: ["a"]}, earn={}, div={}, splits=[]), \
             patch.object(s.threading, "Thread") as th, patch.object(s, "with_korean", side_effect=list):
            data = s.calendar_data()
            self.assertEqual(data["events"], ["a", "b"])
            self.assertTrue(data["loading"])
            th.assert_not_called()


class EventsRoutesTests(unittest.TestCase):
    def test_routes(self):
        from events import routes as r
        from unittest.mock import patch
        rows = [{"date": "2999-01-02", "cap": cap} for cap in [1, 2e11, 1e11]]
        with patch.object(r, "calendar_data", return_value={"earnings": rows, "loading": True}):
            self.assertEqual(r.get_earnings(), {"rows": rows[1:], "loading": True})
            self.assertEqual(r.get_calmonth()["earnings"], rows)


class EventsStatusTests(unittest.TestCase):
    def test_status(self):
        from events import status as s
        from unittest.mock import patch
        with patch.dict(s.CAL, busy=True, ts=930, econ={"d": [1, 2]}, earn={}, div={"a": [], "b": []}, splits=["a"]), \
             patch.object(s, "_extra_status", return_value={"test": True}):
            data = s.calendar_status(1000)["달력"]
            self.assertEqual(data, {"age_sec": 70, "days": {"econ": 1, "earn": 0, "div": 2}, "splits": 1,
                                    "massive": {"test": True}, "loading": True})
