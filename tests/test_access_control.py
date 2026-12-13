import unittest


class AccessControlPathsTests(unittest.TestCase):
    def test_paths(self):
        from access_control import paths as a
        from pathlib import Path
        from secret_vault import data_dir
        self.assertEqual({Path(v).parent for v in (a.AUTH_FILE,a.CODE_FILE,a.SETTINGS_FILE)},{Path(data_dir())})
        self.assertEqual(len({a.AUTH_FILE,a.CODE_FILE,a.SETTINGS_FILE}),3)
