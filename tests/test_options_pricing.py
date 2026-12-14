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


class EnrichmentTests(unittest.TestCase):
    def test_preserve_observed_values(self):
        from options.enrichment import _opt_fill
        from options.iv30 import _opt_iv30

        key = ("X", "2026-12-18", "C", 100)
        row = [100, 1, 2, 1, 2, 0, .25, .4, 0, 0, 0]
        self.assertEqual(_opt_fill({key: row}, {key: 40}, 100, 0), {"oi": 0, "iv": 0, "greeks": 0})
        self.assertEqual(row[5:], [0, .25, .4, 0, 0, 0])
        self.assertIsNone(_opt_iv30([], 100, 0))


class OptionsMaturityTests(unittest.TestCase):
    def test_maturity(self):
        from options.maturity import years_remaining
        from datetime import datetime,timezone
        for month,hour in ((1,21),(7,20)):
            close=datetime(2025,month,17,hour,tzinfo=timezone.utc)
            key=close.date().isoformat()
            self.assertEqual(years_remaining(key,close.timestamp()),0)
            self.assertEqual(years_remaining(key,close.timestamp()-86400),1/365)
            self.assertLess(years_remaining(key,close.timestamp()+1),0)


class OptionsVarianceTests(unittest.TestCase):
    def test_variance(self):
        from options.variance import interpolate_iv30
        self.assertIsNone(interpolate_iv30([]))
        self.assertEqual(interpolate_iv30([(30/365,0.225)]),22.5)
        self.assertEqual(interpolate_iv30([(20/365,0.20),(40/365,0.40)]),34.64)
        self.assertEqual(interpolate_iv30([(50/365,0.40),(45/365,0.2)]),20)


class OptionsIv30Tests(unittest.TestCase):
    def test_iv30(self):
        from options.iv30 import _opt_iv30
        from datetime import datetime,timezone
        when=datetime(2025,1,1,21,tzinfo=timezone.utc).timestamp()
        def row(k,v):
            return [k,0,0,0,0,0,v]
        a={"date":"2025-01-31","calls":[row(99,0.1),row(102,0.35)],"puts":[row(98,0.15),row(102,0.25)]}
        self.assertEqual(_opt_iv30([a],99,when),30)
        self.assertIsNone(_opt_iv30([dict(a,date="2025-01-02")],99,when))
        self.assertIsNone(_opt_iv30([dict(a,puts=[])],99,when))


class OptionsGreeksTests(unittest.TestCase):
    def test_greeks(self):
        from options import greeks as m
        from unittest.mock import patch
        key=("X","2030-02-15","C",100)
        values=[100,1,3,0,0,None,None,0.3,None,0.7,0.8]
        count={"iv":0,"greeks":0}
        with patch.object(m,"_bs_iv",return_value=0.35) as iv,patch.object(m,"_bs_greeks",return_value=(0.5,0.1,0.4,0.2)):
            m.fill_greeks(key,values,101,0.1,count)
            iv.assert_called_once_with("C",101,100,0.1,2.0)
            self.assertEqual(values[6:],[0.35,0.3,0.1,0.7,0.8])
            self.assertEqual(count,{"iv":1,"greeks":1})
