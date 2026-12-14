import unittest

from edition import PUBLIC


class RegionalJapanSymbolsTests(unittest.TestCase):
    def test_symbols(self):
        from regional.japan.symbols import JP_IDX, JP_PERF, JP_SECTORS
        self.assertEqual(JP_IDX[0][0], "^N225")
        self.assertIn("JPY=X", dict(JP_PERF))
        self.assertGreater(len(JP_SECTORS), 0)
        self.assertEqual(len(dict(JP_SECTORS)), len(JP_SECTORS))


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


class RegionalJapanIndicatorsTests(unittest.TestCase):
    def test_indicators(self):
        from regional.japan import indicators as i
        from regional.memo import MEMO
        from unittest.mock import patch
        with patch.dict(MEMO, clear=True), patch.object(i, "em", return_value=[]) as query, \
             patch.object(i, "fred_series", return_value={"JPNASSETS": [("2025-01-01", 50000)]}), \
             patch.object(i, "jgb", return_value={"10년": [("2025/1/2", 3.5)]}):
            result = i.jp_cards({})
            self.assertEqual([row["value"] for row in result["items"]], ["5조 엔", "3.50%"])
            self.assertEqual(query.call_count, 0 if PUBLIC else len(i.JP_STATS))
