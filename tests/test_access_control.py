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


class AccessControlStateTests(unittest.TestCase):
    def test_state(self):
        from access_control import state as s
        self.assertIsNot(s.FAILS,s.RESET)
        self.assertIsNot(s.MAILS,s.TESTS)
        self.assertEqual(len({id(v) for v in (s.FAILS,s.RESET,s.MAILS,s.TESTS)}),4)


class AccessControlAccountFileTests(unittest.TestCase):
    def test_account_file(self):
        from access_control import account_file as a
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from pathlib import Path
        with TemporaryDirectory() as tmp,patch.object(a,"DATA_DIR",tmp),patch.object(a,"AUTH_FILE",str(Path(tmp)/"sample.json")),patch.dict(a.SEEN,stamp=None):
            self.assertEqual(a.load(),{})
            a.save({"item":{"test":1}})
            result=a.load()
            result["item"]["test"]=2
            self.assertEqual(a.load(),{"item":{"test":1}})
            Path(a.AUTH_FILE).write_text("[]",encoding="utf-8")
            with self.assertRaises(ValueError):
                a.load()
