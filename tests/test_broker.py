import unittest


class BrokerStateTests(unittest.TestCase):
    def test_state(self):
        from broker import state
        self.assertIsNot(state.SET_LOCK, state.TOKEN_LOCK)
        self.assertTrue({"value","issued","at","fail_at","revoked"} <= state.TOKEN.keys())
        self.assertIn("settings", state.STATE)


class BrokerConfigTests(unittest.TestCase):
    def test_config(self):
        from broker import config as c
        from unittest.mock import patch
        from pathlib import Path
        self.assertEqual(Path(c.SETTINGS_FILE),Path(c.data_dir()) / "settings.json")
        with patch.dict(c.STATE,settings=(100, {"plain":" a "})), patch.object(c.time,"time",return_value=101), \
             patch.object(c.secret_vault,"get_secret",return_value="stub") as lookup:
            self.assertEqual(c.conf("plain"),"a")
            lookup.assert_not_called()
            self.assertEqual(c.conf("toss_client_id"),"stub")
            lookup.assert_called_once_with("toss_client_id")
        self.assertIsNone(c.RE_KEY_VALUE.fullmatch("a b"))
        self.assertIsNone(c.RE_KEY_VALUE.fullmatch("a"*513))


class BrokerChannelsTests(unittest.TestCase):
    def test_channels(self):
        from broker import channels as c
        self.assertEqual(c.CHANNEL, {"kr":"trade:kr","us":"trade:us"})
        self.assertIs(c.STREAM,c.STREAMS["kr"])
        for store in (c.SUBS,c.DECL,c.STREAMS):
            self.assertIsNot(store["kr"],store["us"])
        self.assertEqual(c.WS_MAX,100)


class BrokerSocketTests(unittest.TestCase):
    def test_socket(self):
        from broker.socket import WS
        from unittest.mock import Mock
        from threading import Lock
        s = WS.__new__(WS)
        s.sock = Mock()
        s.lock, s.parts = Lock(), []
        for n in (1,126,65536):
            s.send(b"x"*n)
            data = s.sock.sendall.call_args.args[0]
            s.buf = data[:-1]
            self.assertIsNone(s._frame())
            s.buf += data[-1:]
            self.assertEqual(s._frame(),(128,1,b"x"*n))
        s.buf = bytes([1,1,65,137,1,1,128,1,66])
        self.assertEqual(s.recv(),"AB")
        self.assertEqual(s.sock.sendall.call_args.args[0][0],138)


class BrokerSubscriptionsTests(unittest.TestCase):
    def test_subscriptions(self):
        from broker import subscriptions as s
        from unittest.mock import patch
        with patch.dict(s.STREAMS["kr"],state="받는 중",last_trade=70), patch.dict(s.STREAMS["us"],rejected={"B":"declined"}), \
             patch.dict(s.SUBS,kr={"A","B"}), patch.dict(s.DECL,kr={"B","C"}), patch.dict(s.US_WANT,at=90,codes={"A":"A","B":"B"}), patch.object(s.time,"time",return_value=100) as now:
            self.assertEqual(s.kr_live_codes(), {"B"})
            self.assertEqual(s.us_wanted(), {"A":"A"})
            now.return_value += 1
            self.assertFalse(s.kr_live_codes())
            self.assertFalse(s.us_wanted())


class BrokerStreamTests(unittest.TestCase):
    def test_stream(self):
        from unittest.mock import patch, Mock
        from broker import stream as s, stream_retry as r
        for code,expected in (("401",1),("403",300)):
            stop = Mock()
            stop.is_set.side_effect = [False,True]
            with patch.object(s,"conf",return_value=True), patch.object(s,"kr_wanted",return_value={"A":"A"}), \
                 patch.dict(r.TOKEN,value="stub"), patch.object(s,"token",return_value="stub"), patch.dict(s.SUBS), \
                 patch.dict(s.DECL), patch.dict(s.STREAMS["kr"]), patch.object(s.random,"uniform",return_value=0), \
                 patch.object(s,"WS", side_effect=r.TossError("stream",code,"offline")):
                s.stream_loop(stop)
                stop.wait.assert_called_once_with(expected)
                self.assertEqual(r.TOKEN["value"],"" if code=="401" else "stub")
                self.assertFalse(s.SUBS["kr"])
                self.assertFalse(s.DECL["kr"])


class BrokerWorkersTests(unittest.TestCase):
    def test_workers(self):
        from broker import workers as w
        from unittest.mock import Mock,patch,call
        group = Mock()
        with patch.dict(w.os.environ,TOSS_THREADS="1"),patch.object(w,"us_loop") as us, patch.object(w,"stream_loop") as stream:
            w.register_workers(group)
            self.assertEqual(group.add.call_args_list,[call("toss-kr",stream,"kr"),call("toss-us",stream,"us"),call("toss-us-rest",us)])
            stream.assert_not_called()
            us.assert_not_called()


class BrokerSettingsTests(unittest.TestCase):
    def test_settings(self):
        from broker import settings as s
        from fastapi import HTTPException
        from unittest.mock import patch
        with patch.object(s.secret_vault,"set_secret") as store, patch.dict(s.TOKEN,value="stub",until=1500), patch.dict(s.STATE):
            for name,value in (("other","a"),("toss_client_id","a b")):
                with self.assertRaises(HTTPException) as e:
                    s.put_key(dict(name=name,value=value))
                self.assertEqual(e.exception.status_code,400)
            store.assert_not_called()
            result = s.put_key(dict(name="toss_client_id",value=" fixture "))
            store.assert_called_once_with("toss_client_id","fixture")
            self.assertEqual(result, {"name":"toss_client_id","ok":True,"set":True})
            self.assertEqual((s.TOKEN["value"],s.TOKEN["until"]), ("",0))


class BrokerDiagnosticsTests(unittest.TestCase):
    def test_diagnostics(self):
        from broker import diagnostics as d
        from unittest.mock import patch
        with patch.object(d,"public_ip",return_value=""), patch.object(d,"conf",return_value="private-sample"), \
             patch.dict(d.TOKEN,value="opaque-fixture",until=105), patch.dict(d.GROUPS,clear=True), patch.object(d.time,"time",return_value=100):
            result = d.status()
            self.assertEqual(result["token"]["left_sec"],5)
            self.assertTrue(all(v is True for v in result["keys"].values()))
            self.assertNotIn("opaque-fixture",str(result))
            self.assertNotIn("private-sample",str(result))


class BrokerProbeTests(unittest.TestCase):
    def test_probe(self):
        from broker import probe as p
        from unittest.mock import patch
        with patch.object(p,"token",side_effect=[True,p.TossError("stage","code","msg","tip")]), \
             patch.object(p,"get",side_effect=[[None,{"symbol":"A","lastPrice":2,"other":3}],{"today":{"date":"2026-01-01"}}]) as prices:
            out = p.test()
            self.assertTrue(out["ok"])
            self.assertEqual(out["prices"],[{"symbol":"A","price":2,"currency":None,"at":None}])
            self.assertEqual(out["us_today"]["date"],"2026-01-01")
            failed = p.test()
            self.assertEqual([failed[k] for k in ("ok","step","code","hint")],[False,"stage","code","tip"])
            self.assertEqual(prices.call_count,2)


class BrokerMountTests(unittest.TestCase):
    def test_mount(self):
        import toss
        from broker import client, config, errors, response, subscriptions, workers
        for name,mod in [("get",client),("conf",config),("TossError",errors),("iso_ms",response),("kr_live_codes",subscriptions),("register_workers",workers)]:
            self.assertIs(getattr(toss,name),getattr(mod,name))
        self.assertEqual([r.path for r in toss.router.routes], ["/api/mkt/toss/"+s for s in ["keys","status","test"]])


class BrokerStreamRetryTests(unittest.TestCase):
    def test_stream_retry(self):
        from broker import stream_retry as m
        from unittest.mock import patch
        with patch.dict(m.TOKEN,value="new",until=302):
            self.assertEqual(m.retry_delay(m.TossError("stream","401","sample"),"old",3),3)
            self.assertEqual((m.TOKEN["value"],m.TOKEN["until"]),("new",302))
            self.assertEqual(m.retry_delay(m.TossError("stream","403","sample"),"new",2),300)
            self.assertEqual(m.retry_delay(TimeoutError(),"new",4),4)
            self.assertEqual(m.retry_delay(m.TossError("stream","401","sample"),"new",1),1)
            self.assertEqual((m.TOKEN["value"],m.TOKEN["until"]),("",0.0))


class BrokerDeclarationTests(unittest.TestCase):
    def test_declaration(self):
        from broker import declaration as m
        from unittest.mock import Mock, patch
        import json
        with patch.dict(m.SUBS,kr={"A"}),patch.dict(m.DECL),patch.dict(m.STREAMS["kr"],redeclare=False,subscribed=1):
            ws=Mock()
            d=m.Declaration("kr")
            wanted={"B":"TWO","A":"ONE"}
            d.update(ws,wanted,10)
            wanted["B"]="changed"
            self.assertEqual(d.names["B"],"TWO")
            self.assertEqual(json.loads(ws.send.call_args.args[0]),[{"type":"trade:kr","codes":["A","B"]}])
            d.update(ws,wanted,11)
            m.STREAMS["kr"]["redeclare"]=True
            d.update(ws,wanted,11)
            self.assertEqual(ws.send.call_count,2)
            d.reset()
            d.update(ws,wanted,11.999)
            self.assertEqual(ws.send.call_count,2)
            d.update(ws,wanted,12)
            self.assertEqual(ws.send.call_count,3)
            ws.send.side_effect=OSError("offline")
            with self.assertRaises(OSError):
                d.update(ws,{},13)
            self.assertEqual((d.sent_at,m.DECL["kr"]),(12,{"A","B"}))
            ws.send.side_effect=None
            d.update(ws,{},13)
            self.assertEqual(ws.send.call_args.args[0],"[]")
            self.assertEqual((m.SUBS["kr"],m.DECL["kr"],m.STREAMS["kr"]["subscribed"]),(set(),set(),0))
