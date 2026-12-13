import unittest


class WeatherKrPathsTests(unittest.TestCase):
    def test_paths(self):
        from weather_kr import paths as m
        from app_paths import BASE
        from pathlib import Path
        from secret_vault import data_dir
        self.assertEqual({Path(m.SETTINGS_FILE).parent,Path(m.USAGE_FILE).parent},{Path(data_dir())})
        self.assertEqual(Path(m.STN_FILE).parent,Path(BASE)/"atlas_data")
        self.assertEqual(Path(m.CATALOG_FILE).parent,Path(BASE))
        self.assertTrue(Path(m.CATALOG_FILE).is_file())


class WeatherKrErrorsTests(unittest.TestCase):
    def test_errors(self):
        from weather_kr.errors import KmaError
        import kma
        self.assertIs(kma.KmaError,KmaError)
        self.assertIsInstance(KmaError("test"),RuntimeError)
