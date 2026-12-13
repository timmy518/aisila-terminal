import unittest


class TradingDayTests(unittest.TestCase):
    def test_weekends_holidays_and_year_boundary(self):
        from datetime import date
        from options.trading_days import _easter, _us_open, _us_step

        self.assertEqual(_easter(2026), date(2026, 4, 5))
        self.assertFalse(_us_open(date(2026, 4, 3)))
        self.assertTrue(_us_open(date(2026, 4, 6)))
        self.assertEqual(_us_step(date(2026, 4, 6), -1), date(2026, 4, 2))
        self.assertEqual(_us_step(date(2026, 12, 31), 1), date(2027, 1, 4))


class NewYorkTests(unittest.TestCase):
    def test_dst_and_wall_time(self):
        from datetime import date, datetime, timezone
        from options.ny_time import _ny_now, _ny_ts

        for month, day, hour in [(3, 6, 21), (3, 9, 20), (10, 30, 20), (11, 2, 21)]:
            when = _ny_ts(date(2026, month, day), 16 * 3600)
            self.assertEqual(datetime.fromtimestamp(when, timezone.utc).hour, hour)
            self.assertEqual(_ny_now(when), datetime(2026, month, day, 16))


class SessionTests(unittest.TestCase):
    def test_provider_boundaries(self):
        from datetime import date
        from options.ny_time import _ny_ts
        from options.sessions import NY_OPEN, NY_CLOSE, _md_session, _live_session

        monday = date(2026, 12, 7)
        opening = _ny_ts(monday, NY_OPEN)
        self.assertFalse(_live_session(opening - 1)[1])
        self.assertTrue(_live_session(opening)[1])
        self.assertFalse(_live_session(_ny_ts(monday, NY_CLOSE))[1])
        self.assertEqual(_md_session(opening)[0], date(2026, 12, 3))
        self.assertEqual(_md_session(opening + 1)[0], date(2026, 12, 4))


class ContractTests(unittest.TestCase):
    def test_osi_variants(self):
        from options.contracts import _opt_parse_occ_symbol

        expected = ("SPXW", "2027-01-15", "P", 4500.125)
        self.assertEqual(_opt_parse_occ_symbol("O:SPXW  270115P04500125"), expected)
        self.assertIsNone(_opt_parse_occ_symbol("SPXW270115#04500125"))
