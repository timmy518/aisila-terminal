import unittest


class RegionalEuropeSymbolsTests(unittest.TestCase):
    def test_symbols(self):
        from regional.europe.symbols import EU_IDX, EU_PERF, EU_SECTORS
        self.assertEqual(EU_IDX[0][0], "^STOXX")
        self.assertIn("EURUSD=X", dict(EU_PERF))
        self.assertGreater(len(EU_SECTORS), 0)
        self.assertEqual(len(dict(EU_SECTORS)), len(EU_SECTORS))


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
