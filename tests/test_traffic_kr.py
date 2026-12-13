import unittest


class TrafficKrFilesTests(unittest.TestCase):
    def test_files(self):
        from traffic_kr.files import SETTINGS_FILE,USAGE_FILE
        from secret_vault import data_dir
        from pathlib import Path
        self.assertEqual(Path(SETTINGS_FILE),Path(data_dir())/"settings.json")
        self.assertEqual(Path(USAGE_FILE),Path(data_dir())/"its_usage.json")
