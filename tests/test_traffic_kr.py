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


class TrafficKrStateTests(unittest.TestCase):
    def test_state(self):
        from traffic_kr import state as m
        with m.LOCK:
            self.assertIsNot(m.USE["api"],m.USE["api_h"])
            self.assertIsNot(m.LIMIT,m.SEED)
            self.assertIsNot(m.LIMIT,m.SAVED)


class TrafficKrErrorsTests(unittest.TestCase):
    def test_errors(self):
        from traffic_kr import errors as m
        import its_quota as q
        self.assertIs(q.QuotaStop,m.QuotaStop)
        self.assertEqual(str(q.QuotaStop(m.REFUSED_TEXT)),q.REFUSED_TEXT)
