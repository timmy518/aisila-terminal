import unittest


class SeriesLabPathsTests(unittest.TestCase):
    def test_paths(self):
        from app_paths import BASE
        from pathlib import Path
        self.assertTrue((Path(BASE)/"lab_catalog.json").is_file())
        self.assertTrue((Path(BASE)/"main.py").is_file())


class SeriesLabPeriodTests(unittest.TestCase):
    def test_period(self):
        from series_lab.period import day_of
        for label, expected in [("1970",0),("1970-02",31),("1970-Q2",90),("1970S2",181),("1970-H2",181),("1970W01",-3)]:
            self.assertEqual(day_of(label),expected)
        for label in ("1970-02-30","1970-Q5","bad"):
            with self.assertRaises(ValueError):
                day_of(label)
