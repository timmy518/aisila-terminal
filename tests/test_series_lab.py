import unittest


class SeriesLabPathsTests(unittest.TestCase):
    def test_paths(self):
        from app_paths import BASE
        from pathlib import Path
        self.assertTrue((Path(BASE)/"lab_catalog.json").is_file())
        self.assertTrue((Path(BASE)/"main.py").is_file())
