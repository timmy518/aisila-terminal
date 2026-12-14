import unittest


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
