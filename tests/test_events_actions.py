import unittest


class EventsNasdaqActionsTests(unittest.TestCase):
    def test_nasdaq_actions(self):
        from events import nasdaq_actions as a
        from datetime import date
        from unittest.mock import patch
        rows = [{"symbol": "AA", "payment_Date": "", "executionDate": ""}, {"symbol": "X"}]
        with patch.object(a, "_div_watched", return_value={"AA": "name"}), \
             patch.object(a, "_nasdaq", return_value={"calendar": {"rows": rows}, "rows": rows}):
            day = date(2026, 1, 1)
            self.assertEqual(a._div_day(day)[0]["pay"], "")
            self.assertEqual(a._splits(day), [])


class EventsMassiveTests(unittest.TestCase):
    def test_massive(self):
        from events import massive as m
        from unittest.mock import patch, Mock
        def response(v, address=None):
            r = Mock()
            r.json.return_value = {"results": [v], "next_url": address}
            return r
        with patch.object(m.secret_vault, "get_secret", return_value="example"), patch.object(m.time, "sleep") as wait, \
             patch.dict(m.CAL_EXTRA, calls=0), patch.object(m.SESSION, "get") as get:
            get.side_effect = [response(1, m.MASSIVE_API + "/next"), response(2), response(3, "https" + "://invalid.test/")]
            self.assertEqual(m._massive("/sample", {"page": 1}), [1, 2])
            wait.assert_called_once_with(15)
            self.assertIsNone(get.call_args.kwargs["params"])
            with self.assertRaises(RuntimeError):
                m._massive("/sample", {})
            self.assertEqual(get.call_count, 3)


class EventsDividendsTests(unittest.TestCase):
    def test_dividends(self):
        from datetime import date
        from events import dividends as d
        from unittest.mock import patch
        day = date(2026, 1, 1)
        rows = [dict(ticker="AA", ex_dividend_date=day.isoformat(), cash_amount=amount, currency=currency)
                for amount, currency in [(1.2, "USD"), (0.3, "USD"), (4, "EUR")]]
        with patch.object(d, "_massive", return_value=rows) as request:
            row, = d._massive_divs(day, day, {"AA": "Test"})
            self.assertEqual(row["rate"], 1.5)
            request.return_value = []
            with self.assertRaises(RuntimeError):
                d._massive_divs(day, day, {})


class EventsSplitsTests(unittest.TestCase):
    def test_splits(self):
        from datetime import date
        from events import splits as s
        from unittest.mock import patch
        day = date(2026, 1, 1)
        row = dict(ticker="AA", execution_date=day.isoformat(), split_to=1, split_from=10, adjustment_type="reverse_split")
        with patch.object(s, "_massive", return_value=[row, row, dict(row, ticker="BB", adjustment_type="other")]):
            item, = s._massive_splits(day, day, {"AA": "name", "BB": "other"})
            self.assertEqual(item["ratio"], "1:10")


class EventsSupplementTests(unittest.TestCase):
    def test_supplement(self):
        from events import supplement as s
        from unittest.mock import patch
        with patch.dict(s.CAL_EXTRA, tried=0, ts=0, calls=0), patch.object(s, "_div_watched") as watched, \
             patch.object(s.secret_vault, "has_secret", return_value=False) as ready:
            s._refresh_extra(None, None)
            self.assertFalse(s._extra_status(5)["key_set"])
            ready.return_value = True
            s.CAL_EXTRA["ts"] = s.time.time()
            s._refresh_extra(None, None)
            watched.assert_not_called()
            self.assertEqual(s.CAL_EXTRA["calls"], 0)


class EventsMergeTests(unittest.TestCase):
    def test_merge(self):
        from events.merge import _with_extra
        original = [{"date": "2026-01-02", "sym": "BRK-B"}]
        extra = [{"date": "2026-01-02", "sym": "BRK.B"}, {"date": "2026-01-01", "sym": "OTHER"}]
        self.assertEqual(_with_extra(original, extra), [extra[1], original[0]])
        self.assertEqual(len(original), 1)
