import unittest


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
