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
