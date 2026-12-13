import unittest


class AccessControlPathsTests(unittest.TestCase):
    def test_paths(self):
        from access_control import paths as a
        from pathlib import Path
        from secret_vault import data_dir
        self.assertEqual({Path(v).parent for v in (a.AUTH_FILE,a.CODE_FILE,a.SETTINGS_FILE)},{Path(data_dir())})
        self.assertEqual(len({a.AUTH_FILE,a.CODE_FILE,a.SETTINGS_FILE}),3)


class AccessControlPolicyTests(unittest.TestCase):
    def test_policy(self):
        from access_control import policy as p
        self.assertTrue(p.RE_ID.fullmatch("test_123"))
        self.assertFalse(p.RE_ID.fullmatch("a b"))
        self.assertTrue(p.RE_MAIL.fullmatch("example@example.com"))
        self.assertFalse(p.RE_HOST.fullmatch("bad host"))
        self.assertEqual(p.DAYS,365)
        self.assertIn("/login",p.OPEN)
