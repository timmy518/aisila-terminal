import unittest

from edition import PUBLIC


class RegionalChinaSymbolsTests(unittest.TestCase):
    def test_symbols(self):
        from regional.china.symbols import CN_IDX, CN_PERF, CN_SECTORS
        self.assertEqual(CN_IDX[0][0], "000001.SS")
        self.assertIn("CNH=X", dict(CN_PERF))
        self.assertGreater(len(CN_SECTORS), 0)
        self.assertEqual(len(dict(CN_SECTORS)), len(CN_SECTORS))


class RegionalEastmoneyTests(unittest.TestCase):
    def test_eastmoney(self):
        from regional import eastmoney as e
        from unittest.mock import patch
        rows = [{"REPORT_DATE": "2025-02-01", "v": "4"}, {"REPORT_DATE": "2025-01-01", "v": "3"}, {}]
        self.assertEqual(e.em_points(rows, "v"), [("2025-01", 3), ("2025-02", 4)])
        with patch.object(e, "get") as query:
            query.return_value.json.return_value = {"result": {"data": rows}}
            if PUBLIC:
                self.assertEqual(e.em("test"), [])
                query.assert_not_called()
            else:
                self.assertEqual(e.em("test"), rows)
                query.return_value.json.return_value = {}
                with self.assertRaises(RuntimeError):
                    e.em("test")


class RegionalChinaIndicatorsTests(unittest.TestCase):
    def test_indicators(self):
        from regional.china import indicators as i
        from regional.memo import MEMO
        from unittest.mock import patch
        with patch.dict(MEMO, clear=True), patch.object(i, "em", return_value=[{"TRADE_DATE": "2025-01", "LPR1Y": 3, "LPR5Y": 3.5}]) as request:
            values = [row["value"] for row in i.cn_cards({})["items"]]
            if PUBLIC:
                self.assertEqual(values, [])
                request.assert_not_called()
            else:
                self.assertEqual(values, ["3.00%", "3.50%"])


class RegionalChinaYieldsTests(unittest.TestCase):
    def test_yields(self):
        from regional.china import yields as y
        from regional.memo import MEMO
        from unittest.mock import patch
        rows = [{"SOLAR_DATE": "2025-01-02", y.CN_YIELDS["2년"]: 2}, {"SOLAR_DATE": "2025-01-01", y.CN_YIELDS["2년"]: 1}]
        with patch.dict(MEMO, clear=True), patch.object(y, "em", return_value=rows) as get:
            series = y.cn_yields()
            if PUBLIC:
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
        with patch.object(r, "cn_yields", return_value={k: [("2025-01-01", n)] for n, k in enumerate(CN_YIELDS)}) as fetch_rates:
            if PUBLIC:
                self.assertIsNone(r.cn_curve({}))
                self.assertIsNone(r.cn_rate_rows({}))
                fetch_rates.assert_not_called()
            else:
                self.assertEqual(len(r.cn_curve({})["points"]), 4)
                self.assertEqual(r.cn_rate_rows({})["rows"][-1]["value"], "-2.00%p")
