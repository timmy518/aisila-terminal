import unittest


class BrokerNoticesHttpTests(unittest.TestCase):
    def test_http(self):
        from broker.notices import http_notice
        import toss as auth
        import toss as quotes
        from unittest.mock import patch,Mock
        from urllib.parse import quote
        from threading import Lock
        sample="demo value/with?query"
        for code in ("expired-token","invalid-token","token-revoked","invalid_client","ip-not-allowed","maintenance"):
            self.assertEqual(http_notice(401,{"code":code,"message":sample}), (code,"HTTP 401 "+code))
        for err in ("invalid_client",{"code":"invalid_client","message":sample},{"code":sample},[sample]):
            r=Mock(status_code=401,headers={})
            r.json.return_value={"error":err,"error_description":sample+" "+quote(sample,safe="")}
            with patch.dict(auth.TOKEN,value="",at=0,fail_at=0),patch.object(auth,"conf",return_value=sample), \
                 patch.object(auth,"pace"),patch.object(auth,"learn"),patch.object(auth.HTTP,"post",return_value=r):
                with self.assertRaises(auth.TossError) as failure:
                    auth.token()
                ex=failure.exception
                self.assertNotIn("demo",str((auth.TOKEN["fail"],ex.message,ex.code,ex.tip)))
                self.assertIn("401",ex.message)
        r=Mock(status_code=400,headers={})
        r.json.return_value={"error":{"code":sample,"message":sample}}
        with patch.object(quotes,"token",return_value=sample),patch.object(quotes,"pace"),patch.object(quotes,"learn"), \
             patch.dict(quotes.STATE),patch.object(quotes,"group",return_value={"calls":0,"hist":[],"lock":Lock()}), \
             patch.object(quotes.HTTP,"get",return_value=r):
            with self.assertRaises(quotes.TossError) as failure:
                quotes.get("/api/v1/prices")
            ex=failure.exception
            self.assertNotIn("demo",str((ex.code,ex.message,quotes.STATE["error"])))
            self.assertIn("400",ex.message)
