import unittest


class AccessControlPathsTests(unittest.TestCase):
    def test_paths(self):
        from access_control import paths as a
        from pathlib import Path
        from secret_vault import data_dir
        self.assertEqual({Path(v).parent for v in (a.AUTH_FILE,a.CODE_FILE,a.SETTINGS_FILE)},{Path(data_dir())})
        self.assertEqual(len({a.AUTH_FILE,a.CODE_FILE,a.SETTINGS_FILE}),3)


class AccessControlStateTests(unittest.TestCase):
    def test_state(self):
        from access_control import state as s
        self.assertIsNot(s.FAILS,s.RESET)
        self.assertIsNot(s.MAILS,s.TESTS)
        self.assertEqual(len({id(v) for v in (s.FAILS,s.RESET,s.MAILS,s.TESTS)}),4)


class AccessControlPageTests(unittest.TestCase):
    def test_page(self):
        import hashlib, shutil, subprocess
        from access_control.page import DIRECTORY, PARTS, PAGE
        self.assertEqual(hashlib.sha256(PAGE.encode()).hexdigest(),"e5a1e8b867a5754c91f44cbd2282098818a53d443caaf1e63852ae8dcc60ffb9")
        self.assertEqual({p.name for p in DIRECTORY.iterdir() if p.is_file() and p.suffix in (".css",".js",".html")},set(PARTS)|{"page.html"})
        self.assertEqual(len(PARTS),len(set(PARTS)))
        if shutil.which("node"):
            script=PAGE.split("<script>")[1].split("</script>")[0]
            checked=subprocess.run([shutil.which("node"),"--check"],input=script.encode(),timeout=20,capture_output=True)
            self.assertEqual(checked.returncode,0,checked.stderr.decode("utf-8","replace"))


class AccessControlLoginPageTests(unittest.TestCase):
    def test_login_page(self):
        from access_control.login_page import login_page
        from access_control.page import PAGE
        import asyncio
        result=asyncio.run(login_page())
        self.assertEqual(result.body,PAGE.encode())
        self.assertEqual(result.headers["cache-control"],"no-store")


class AccessControlSetupTests(unittest.TestCase):
    def test_setup(self):
        from access_control import setup as m
        from unittest.mock import patch
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from secrets import token_hex
        with TemporaryDirectory() as tmp,patch.object(m,"CODE_FILE",str(Path(tmp)/"setup")),patch.object(m,"who",return_value="test"), \
             patch.object(m,"blocked",return_value=0),patch.object(m,"state",side_effect=[{},{"user":{"id":"sample"}}]), \
             patch.object(m,"set_user") as save,patch.object(m,"give_cookie",return_value=True):
            code=token_hex(4)
            Path(m.CODE_FILE).write_text(code,encoding="utf-8")
            self.assertTrue(m.auth_setup(object(),{"id":"sample","pw":token_hex(8),"code":code}))
            self.assertFalse(Path(m.CODE_FILE).exists())
            self.assertEqual(m.auth_setup(object(),{}).status_code,409)
            save.assert_called_once()


class AccessControlLoginTests(unittest.TestCase):
    def test_login(self):
        from access_control import login as m
        from unittest.mock import patch
        record={"user":{"id":"sample","hash":"sample-result","salt":"00"}}
        with patch.object(m,"FAILS",{}),patch.object(m,"who",return_value="test"),patch.object(m,"blocked",return_value=0), \
             patch.object(m,"state",return_value=record),patch.object(m,"digest",side_effect=["other","sample-result"]), \
             patch.object(m,"give_cookie",return_value=True) as cookie:
            self.assertEqual(m.auth_login(object(),{"id":"sample"}).status_code,401)
            self.assertEqual(len(m.FAILS["test"]),1)
            cookie.assert_not_called()
            self.assertTrue(m.auth_login(object(),{"id":"sample"}))
            cookie.assert_called_once()
            self.assertFalse(m.FAILS)


class AccessControlLogoutTests(unittest.TestCase):
    def test_logout(self):
        from access_control.logout import auth_logout
        from access_control.policy import COOKIE
        from http.cookies import SimpleCookie
        import asyncio
        result=asyncio.run(auth_logout())
        self.assertEqual(result.status_code,200)
        cookie=SimpleCookie(result.headers["set-cookie"])[COOKIE]
        self.assertEqual(cookie["max-age"],"0")
        self.assertEqual(cookie["path"],"/")


class AccessControlChangeTests(unittest.TestCase):
    def test_change(self):
        from access_control import change as m
        from types import SimpleNamespace
        from unittest.mock import patch
        record={"user":{"id":"sample","hash":"sample-result","salt":"00","ver":"old"}}
        request=SimpleNamespace(cookies={})
        with patch.object(m,"FAILS",{}),patch.object(m,"who",return_value="test"),patch.object(m,"blocked",return_value=0), \
             patch.object(m,"session_of",side_effect=[None,{},{}]),patch.object(m,"state",return_value=record), \
             patch.object(m,"digest",side_effect=["other","sample-result"]),patch.object(m,"save") as save, \
             patch.object(m,"give_cookie",return_value=True):
            self.assertEqual(m.auth_change(request,{}).status_code,401)
            self.assertEqual(m.auth_change(request,{}).status_code,403)
            save.assert_not_called()
            self.assertTrue(m.auth_change(request,{"id":"updated"}))
            self.assertEqual(record["user"]["id"],"updated")
            self.assertNotEqual(record["user"]["ver"],"old")
            save.assert_called_once_with(record)


class AccessControlAccountPageTests(unittest.TestCase):
    def test_account_page(self):
        from access_control.account_page import account_page
        from access_control.page import PAGE
        import asyncio
        result=asyncio.run(account_page())
        self.assertEqual(result.body,PAGE.encode())
        self.assertEqual(result.headers["cache-control"],"no-store")


class AccessControlRegistrationTests(unittest.TestCase):
    def test_registration(self):
        import auth
        from access_control.secrets import _api_token
        from fastapi import FastAPI
        from unittest.mock import patch
        app=FastAPI(openapi_url=None)
        with patch.object(auth,"state") as init:
            auth.install(app)
            init.assert_called_once()
        self.assertIs(auth._api_token,_api_token)
        self.assertEqual(len(app.user_middleware),1)
        self.assertEqual([r.path for r in app.routes],[
            "/login","/auth/state","/auth/mail","/auth/setup","/auth/login","/auth/logout",
            "/auth/change","/auth/recover","/auth/mailtest","/auth/reset","/account",
        ])
