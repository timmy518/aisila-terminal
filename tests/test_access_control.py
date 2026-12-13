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


class AccessControlSecretsTests(unittest.TestCase):
    def test_secrets(self):
        from access_control import secrets as a
        from unittest.mock import patch,mock_open,call
        import auth
        self.assertIs(auth._api_token,a._api_token)
        with patch.object(a.secret_vault,"get_secret",return_value="temporary") as get,patch("builtins.open",mock_open(read_data='{"theme":" light "}')) as read:
            a._session_secret()
            a._api_token()
            self.assertEqual(get.call_args_list,[call("auth.secret",strict=True),call("auth.api_token",strict=True)])
            read.assert_not_called()
            self.assertEqual(a.setting("theme"),"light")
            self.assertEqual(a.setting("auth.secret"),"temporary")


class AccessControlBootstrapTests(unittest.TestCase):
    def test_bootstrap(self):
        from access_control import bootstrap as b
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from unittest.mock import patch
        with TemporaryDirectory() as tmp,patch.object(b,"DATA_DIR",tmp),patch.object(b,"CODE_FILE",str(Path(tmp)/"setup")), \
             patch.object(b,"load",return_value={}) as read,patch.object(b.secret_vault,"set_many") as save, \
             patch.object(b,"_session_secret",return_value="present"),patch.object(b,"_api_token",return_value="present"):
            self.assertEqual(b.state(),{})
            first=Path(b.CODE_FILE).read_bytes()
            b.state()
            self.assertTrue(first and Path(b.CODE_FILE).read_bytes()==first)
            read.return_value={"user":{"id":"sample"}}
            self.assertEqual(b.state(),read.return_value)
            save.assert_not_called()


class AccessControlPasswordsTests(unittest.TestCase):
    def test_passwords(self):
        from access_control import passwords as p
        from secrets import token_hex
        self.assertTrue(p.same("값","값"))
        self.assertFalse(p.same("값","다름"))
        value=token_hex(12)
        self.assertEqual(p.check_new("sample",value),"")
        self.assertTrue(p.check_new("sample","short"))
        self.assertTrue(p.check_new("invalid space",value))
        self.assertFalse(p.same(p.digest(value,token_hex(16)),p.digest(value,token_hex(16))))


class AccessControlUserTests(unittest.TestCase):
    def test_user(self):
        from access_control import user as u
        from unittest.mock import patch
        from secrets import token_hex
        sample=token_hex(16)
        record={}
        with patch.object(u,"save") as save:
            u.set_user(record,"sample",sample)
            old=record["user"]["ver"]
            u.set_user(record,"sample",sample)
            self.assertTrue(old!=record["user"]["ver"])
            self.assertEqual(save.call_count,2)
            self.assertFalse(sample in str(record))


class AccessControlSessionTests(unittest.TestCase):
    def test_session(self):
        from access_control import session as s
        from unittest.mock import patch
        import secrets
        account={"user":{"id":"sample","ver":"first"}}
        payload=dict(account["user"],exp=200)
        with patch.object(s,"_session_secret",return_value=secrets.token_hex(32)),patch.object(s.time,"time",return_value=100) as now:
            signed=s.sign(account,payload)
            self.assertEqual(s.session_of(account,signed),payload)
            self.assertIsNone(s.session_of({"user":dict(account["user"],ver="second")},signed))
            now.return_value=200
            self.assertIsNone(s.session_of(account,signed))


class AccessControlIdentityTests(unittest.TestCase):
    def test_identity(self):
        from access_control import identity as i
        from types import SimpleNamespace
        from unittest.mock import patch
        from secrets import token_hex
        value=token_hex(12)
        req=SimpleNamespace(headers={},cookies={})
        with patch.object(i,"state",return_value={"user":{"id":"test"}}),patch.object(i,"_api_token",return_value=value),patch.object(i,"session_of",return_value=None) as check:
            self.assertFalse(i.logged(req))
            check.return_value={"id":"test"}
            self.assertTrue(i.logged(req))
            req.headers["x-api-token"]=value
            check.reset_mock()
            self.assertTrue(i.logged(req))
            check.assert_not_called()


class AccessControlRequestTests(unittest.TestCase):
    def test_request(self):
        from access_control import request as r
        from types import SimpleNamespace
        req=SimpleNamespace(headers={},client=SimpleNamespace(host="local"),url=SimpleNamespace(scheme="http"))
        self.assertEqual(r.who(req),"local")
        self.assertFalse(r.secure(req))
        req.headers={"x-forwarded-for":"first, last ","x-forwarded-proto":"https"}
        self.assertEqual(r.who(req),"last")
        self.assertTrue(r.secure(req))


class AccessControlResponsesTests(unittest.TestCase):
    def test_responses(self):
        from access_control.responses import say
        import json
        r=say(False,"안내",409,field="sample")
        self.assertEqual(r.status_code,409)
        self.assertEqual(json.loads(r.body),{"ok":False,"note":"안내","field":"sample"})


class AccessControlThrottleTests(unittest.TestCase):
    def test_throttle(self):
        from access_control import throttle as t
        from unittest.mock import patch
        with patch.dict(t.FAILS,{"example":[1,2,3,4,5],"old":[-900]},clear=True),patch.object(t.time,"time",return_value=12) as now:
            self.assertGreater(t.blocked("example"),0)
            self.assertNotIn("old",t.FAILS)
            now.return_value=1000
            self.assertEqual(t.blocked("example"),0)
            self.assertFalse(t.FAILS)


class AccessControlCookiesTests(unittest.TestCase):
    def test_cookies(self):
        from access_control import cookies as c
        from unittest.mock import patch,Mock
        resp=Mock()
        with patch.object(c,"secure",return_value=True),patch.object(c,"sign",return_value="temporary"):
            self.assertIs(c.give_cookie(resp,object(),{"user":{"id":"sample","ver":"test"}}),resp)
            self.assertEqual(resp.set_cookie.call_args.kwargs,dict(httponly=True,secure=True,samesite="lax",path="/",max_age=c.DAYS*86400))


class AccessControlMailConfigTests(unittest.TestCase):
    def test_mail_config(self):
        from access_control import mail_config as m
        from unittest.mock import patch
        with patch.object(m,"load",return_value={"mail":{"user":"sample@example.com","host":"example.com","port":"465"}}), \
             patch.object(m.secret_vault,"get_secret",return_value="") as get,patch.object(m,"setting") as fallback:
            cfg=m.mail_conf()
            self.assertEqual((cfg["to"],cfg["host"],cfg["port"]),("sample@example.com","example.com",465))
            get.assert_called_once_with("auth.mail_pass")
            fallback.assert_not_called()


class AccessControlMailErrorsTests(unittest.TestCase):
    def test_mail_errors(self):
        from access_control import mail_errors as m
        from smtplib import SMTPAuthenticationError
        self.assertEqual(m.masked("sample@example.com"),"sa****@example.com")
        self.assertEqual(m.masked("no-address"),"")
        message=m.refused({"host":"smtp.gmail.com"},SMTPAuthenticationError(534,b"sign-in rejected"))
        self.assertIn("앱 비밀번호",message)


class AccessControlMailDeliveryTests(unittest.TestCase):
    def test_mail_delivery(self):
        from access_control import mail_delivery as m
        from unittest.mock import patch
        from secrets import token_hex
        cfg={"host":"example.com","user":"test@example.com","to":"test@example.com","pass":token_hex(4),"port":587}
        with patch.object(m,"mail_conf",return_value=cfg),patch.object(m.smtplib,"SMTP") as relay,patch.object(m.smtplib,"SMTP_SSL") as ssl:
            self.assertEqual(m.send_mail("sample","test"),"")
            receiver=relay.return_value.__enter__.return_value
            receiver.starttls.assert_called_once()
            receiver.send_message.assert_called_once()
            cfg["port"]=465
            self.assertEqual(m.send_mail("sample","test"),"")
            ssl.return_value.__enter__.return_value.send_message.assert_called_once()
            cfg["user"]=""
            self.assertTrue(m.send_mail("sample","test"))
            self.assertEqual((relay.call_count,ssl.call_count),(1,1))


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


class AccessControlGuardTests(unittest.TestCase):
    def test_guard(self):
        from access_control import guard as g
        from types import SimpleNamespace
        from unittest.mock import AsyncMock,patch
        import asyncio
        request=SimpleNamespace(url=SimpleNamespace(path="/"),headers={"accept":"text/html"},cookies={},method="GET")
        next_call=AsyncMock()
        with patch.object(g,"state",return_value={}),patch.object(g,"_api_token",return_value=""):
            self.assertEqual(asyncio.run(g.guard(request,next_call)).status_code,302)
            request.url.path="/api/data"
            self.assertEqual(asyncio.run(g.guard(request,next_call)).status_code,401)
            next_call.assert_not_awaited()
            request.url.path="/login"
            asyncio.run(g.guard(request,next_call))
            next_call.assert_awaited_once_with(request)


class AccessControlLoginPageTests(unittest.TestCase):
    def test_login_page(self):
        from access_control.login_page import login_page
        from access_control.page import PAGE
        import asyncio
        result=asyncio.run(login_page())
        self.assertEqual(result.body,PAGE.encode())
        self.assertEqual(result.headers["cache-control"],"no-store")


class AccessControlSessionInfoTests(unittest.TestCase):
    def test_session_info(self):
        from access_control import session_info as m
        from unittest.mock import patch
        from types import SimpleNamespace
        import asyncio
        mail={"user":"sample@example.com","pass":"temporary","to":"sample@example.com","raw":{},"host":"example.com","port":587}
        request=SimpleNamespace(cookies={})
        with patch.object(m,"state",return_value={"user":{"id":"sample"}}),patch.object(m,"mail_conf",return_value=mail), \
             patch.object(m,"logged",side_effect=[False,True]),patch.object(m,"session_of",side_effect=[None,{"id":"sample"}]):
            guest=asyncio.run(m.auth_state(request))
            self.assertIsNone(guest["id"])
            self.assertEqual(guest["mail_to"],"")
            self.assertNotIn("mail_form",guest)
            member=asyncio.run(m.auth_state(request))
            self.assertTrue(member["mail_form"]["has_pass"])
            self.assertNotIn("temporary",str(member))


class AccessControlMailSettingsTests(unittest.TestCase):
    def test_mail_settings(self):
        from access_control import mail_settings as m
        from types import SimpleNamespace
        from unittest.mock import patch
        from secrets import token_hex
        request=SimpleNamespace(cookies={})
        value=token_hex(16)
        record={"user":{"salt":"00","hash":"temporary"}}
        with patch.object(m,"state",return_value=record),patch.object(m,"session_of",side_effect=[None,{}]),patch.object(m,"who",return_value="test"), \
             patch.object(m,"blocked",return_value=0),patch.object(m,"digest",return_value="temporary"),patch.object(m,"save") as save, \
             patch.object(m.secret_vault,"set_secret") as store:
            self.assertEqual(m.auth_mail(request,{}).status_code,401)
            store.assert_not_called()
            result=m.auth_mail(request,{"user":"sample@example.com","host":"example.com","pass":value})
            self.assertEqual(result.status_code,200)
            self.assertTrue(store.call_args.args==("auth.mail_pass",value))
            self.assertFalse(value in str(save.call_args.args))
            self.assertFalse(value in result.body.decode())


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


class AccessControlRecoverTests(unittest.TestCase):
    def test_recover(self):
        from access_control import recover as m
        from unittest.mock import patch
        with patch.object(m,"MAILS",[]),patch.object(m,"RESET",{}),patch.object(m,"state",return_value={"user":{"id":"sample"}}), \
             patch.object(m.time,"time",return_value=345600),patch.object(m,"send_mail",side_effect=["unavailable",None]) as sender:
            self.assertEqual(m.auth_recover().status_code,502)
            self.assertFalse(m.MAILS)
            self.assertFalse(m.RESET)
            self.assertEqual(m.auth_recover().status_code,200)
            self.assertEqual(m.RESET["exp"],346500)
            self.assertEqual(set(m.RESET),{"hash","exp","tries"})
            self.assertEqual(m.auth_recover().status_code,429)
            self.assertEqual(sender.call_count,2)


class AccessControlMailTestTests(unittest.TestCase):
    def test_mail_test(self):
        from access_control import mail_test as m
        from types import SimpleNamespace
        from unittest.mock import patch
        request=SimpleNamespace(cookies={})
        with patch.object(m,"TESTS",[]),patch.object(m,"state",return_value={"user":{"id":"sample"}}), \
             patch.object(m,"session_of",side_effect=[None,{},{}]),patch.object(m,"send_mail",return_value=None) as sender, \
             patch.object(m,"mail_conf",return_value={"to":"sample@example.com"}):
            self.assertEqual(m.auth_mailtest(request).status_code,401)
            result=m.auth_mailtest(request)
            self.assertEqual(result.status_code,200)
            self.assertIn("sa****@example.com",result.body.decode())
            self.assertNotIn("sample@example.com",result.body.decode())
            self.assertEqual(m.auth_mailtest(request).status_code,429)
            sender.assert_called_once()


class AccessControlResetTests(unittest.TestCase):
    def test_reset(self):
        from access_control import reset as m
        from hashlib import sha256
        from secrets import token_hex
        from unittest.mock import patch
        code=token_hex(8)
        data={"code":code,"pw":token_hex(12)}
        window={"hash":sha256(code.encode()).hexdigest(),"exp":100,"tries":0}
        with patch.object(m,"RESET",window),patch.object(m,"FAILS",{}),patch.object(m,"state",return_value={"user":{"id":"sample"}}), \
             patch.object(m,"who",return_value="test"),patch.object(m,"blocked",return_value=0),patch.object(m,"set_user") as save, \
             patch.object(m,"give_cookie",return_value=True),patch.object(m.time,"time",return_value=100):
            self.assertEqual(m.auth_reset(object(),data).status_code,403)
            save.assert_not_called()
            window["exp"]=200
            self.assertTrue(m.auth_reset(object(),data))
            self.assertFalse(window)
            self.assertEqual(m.auth_reset(object(),data).status_code,403)
            save.assert_called_once()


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
