import unittest


class TrafficKrFilesTests(unittest.TestCase):
    def test_files(self):
        from traffic_kr.files import SETTINGS_FILE,USAGE_FILE
        from secret_vault import data_dir
        from pathlib import Path
        self.assertEqual(Path(SETTINGS_FILE),Path(data_dir())/"settings.json")
        self.assertEqual(Path(USAGE_FILE),Path(data_dir())/"its_usage.json")


class TrafficKrLimitsTests(unittest.TestCase):
    def test_limits(self):
        from traffic_kr import limits as m
        self.assertEqual(set(m.STOP_AT),set(m.WHAT))
        self.assertTrue(all(0<n<1 for n in m.STOP_AT.values()))
        self.assertLess(m.STOP_AT["cctv"],m.STOP_AT["map"])
        self.assertIn("trafficInfo",m.API_KO)
        self.assertGreater(m.REST,0)
