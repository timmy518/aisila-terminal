import unittest


class BrokerLimitsTests(unittest.TestCase):
    def test_limits(self):
        from broker.limits import ALLOWED, DOC_LIMIT, SAFETY
        def categories(url):
            return [g for rx,g in ALLOWED if rx.fullmatch(url)]
        self.assertEqual(categories("/api/v1/prices"), ["MARKET_DATA"])
        self.assertEqual(categories("/api/v1/stocks/000001/securities-lending"), ["STOCK_TRADING_TREND"])
        self.assertEqual(categories("/api/v1/not-allowed"), [])
        self.assertTrue({g for _,g in ALLOWED} <= set(DOC_LIMIT))
        self.assertEqual(SAFETY,0.8)


class BrokerQuotaTests(unittest.TestCase):
    def test_quota(self):
        from broker import quota as q
        from unittest.mock import patch
        with patch.object(q,"GROUPS",{}), patch.object(q.time,"time",return_value=100):
            g = q.group("STOCK")
            self.assertEqual(q.limit_of("STOCK"),5)
            g.update(seen=2,hist=[90,91,99])
            self.assertEqual(q.usage("STOCK"),0.1)
            self.assertEqual(g["hist"],[91,99])
            self.assertIsNot(g,q.group("AUTH"))


class BrokerPacingTests(unittest.TestCase):
    def test_pacing(self):
        from broker import pacing as p, quota
        from unittest.mock import patch
        with patch.object(quota, "GROUPS",{}), patch.object(p.time,"time",return_value=100), patch.object(p.time,"sleep") as wait:
            group = p.group("STOCK")
            group.update(pause=104,next=102)
            wait.side_effect = lambda delay: self.assertFalse(group["lock"].locked())
            p.pace("STOCK")
            wait.assert_called_once_with(4)
            self.assertAlmostEqual(group["next"],104.25)


class BrokerFeedbackTests(unittest.TestCase):
    def test_feedback(self):
        from types import SimpleNamespace
        from unittest.mock import patch
        from broker import feedback as f, quota
        with patch.object(quota,"GROUPS",{}), patch.object(f.time,"time",return_value=10), patch.object(f.random,"uniform",return_value=0):
            g = f.group("STOCK")
            f.learn("STOCK",SimpleNamespace(status_code=429,headers={"Retry-After":"1.5"}))
            self.assertEqual(g["pause"],11.5)
            f.learn("STOCK",SimpleNamespace(status_code=429,headers={"Retry-After":"?"}))
            self.assertEqual(g["pause"],12)
            f.learn("STOCK",SimpleNamespace(status_code=200,headers={"X-RateLimit-Limit":"9","X-RateLimit-Remaining":"1","X-RateLimit-Reset":"4"}))
            self.assertEqual((g["pause"],g["streak"],g["seen"]),(14,0,9))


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


class BrokerErrorsTests(unittest.TestCase):
    def test_errors(self):
        from broker.errors import TossError, stamp
        e = TossError("stage","code","x"*130,"tip")
        self.assertEqual((e.step,e.code,e.tip),("stage","code","tip"))
        self.assertTrue(stamp(e).endswith("TossError: "+"x"*120))


class BrokerDiagnosisTests(unittest.TestCase):
    def test_diagnosis(self):
        from broker import diagnosis as d
        from unittest.mock import patch
        with patch.object(d,"conf",return_value="test.invalid"), patch.object(d.socket,"gethostbyname",side_effect=[OSError(),"192.0.2.1"]):
            self.assertEqual(d.public_ip(),"")
            self.assertIn("192.0.2.1", d.hint(403,"ip-not-allowed"))
        self.assertIn("점검", d.hint(503,"maintenance"))
        self.assertEqual(d.hint(500,"other"),"")


class BrokerResponseTests(unittest.TestCase):
    def test_response(self):
        from broker.response import safe_json, iso_ms
        from unittest.mock import Mock
        r = Mock()
        r.json.side_effect = [[1], ValueError(), {"x":1}]
        self.assertEqual([safe_json(r) for i in range(3)],[{},{},{"x":1}])
        self.assertEqual(iso_ms("1970-01-01T09:00:01.125+09:00"),1125)
        self.assertEqual(iso_ms("bad"),0)


class BrokerTransportTests(unittest.TestCase):
    def test_transport(self):
        from broker.transport import HTTP, API
        self.assertTrue(API.startswith("https://"))
        self.assertNotIn("Authorization", HTTP.headers)
        self.assertIsNone(HTTP.auth)


class BrokerPrecisionTests(unittest.TestCase):
    def test_precision(self):
        from broker.response import iso_ms
        self.assertEqual(iso_ms("1970-01-01T09:00:01.001+09:00"),1001)
        self.assertEqual(iso_ms("1969-12-31T23:59:59.998100Z"),-1)
        self.assertEqual(iso_ms("2026-01-01T09:00:00.123456+09:00"),1767225600123)
        self.assertEqual(iso_ms("2026-01-01T00:00:00.123Z"),1767225600123)


class BrokerTokensTests(unittest.TestCase):
    def test_tokens(self):
        from broker import tokens as t
        from unittest.mock import patch, Mock
        res = Mock(status_code=200)
        res.json.return_value = {"access_token":"fixture", "expires_in":600}
        with patch.dict(t.TOKEN, value="cached",until=1121,at=0,fail_at=0), patch.object(t,"conf",return_value="sample"), \
             patch.object(t.time,"time",return_value=1000), patch.object(t,"learn"), patch.object(t,"pace"), patch.object(t.HTTP,"post",return_value=res) as post:
            self.assertEqual(t.token(),"cached")
            post.assert_not_called()
            t.TOKEN["until"] -= 1
            self.assertEqual(t.token(),"fixture")
            self.assertEqual(t.TOKEN["until"],1600)
            t.TOKEN.update(value="",fail_at=990)
            with self.assertRaises(t.TossError) as err:
                t.token()
            self.assertEqual(err.exception.code,"wait")
            post.assert_called_once()


class BrokerClientTests(unittest.TestCase):
    def test_client(self):
        from broker import client as c, quota
        from unittest.mock import patch, Mock
        def response(status, code):
            m = Mock(status_code=status)
            m.json.return_value = {"error":{"code":code},"result":[1]}
            return m
        with patch.object(quota, "GROUPS", {}), patch.object(c,"pace"), patch.object(c,"learn"), patch.object(c,"token",return_value="stub"), \
             patch.dict(c.TOKEN,value="stub",revoked=0), patch.dict(c.STATE), patch.object(c.HTTP, "get") as call:
            with self.assertRaises(c.TossError):
                c.get("/other")
            call.assert_not_called()
            call.side_effect = [response(401,"token-revoked"),response(200,""),response(429,"limit"),response(429,"limit")]
            self.assertEqual(c.get("/api/v1/prices"),[1])
            self.assertEqual((c.TOKEN["value"],c.TOKEN["revoked"]),("",1))
            with self.assertRaises(c.TossError):
                c.get("/api/v1/prices")
            self.assertEqual(call.call_count,4)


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


class BrokerUsStateTests(unittest.TestCase):
    def test_us_state(self):
        from broker import us_state as u
        self.assertEqual(u.HOURS["dayMarket"],4)
        self.assertEqual(u.HOURS["regularMarket"],1)
        self.assertEqual(set(u.HOURS), set(u.SESSION_KO))
        self.assertTrue(u.RE_US.fullmatch("ABC-A"))
        self.assertFalse(u.RE_US.fullmatch("ABC.A"))
        self.assertEqual(u.US_BATCH,200)


class BrokerCalendarTests(unittest.TestCase):
    def test_calendar(self):
        from broker import calendar as c
        from unittest.mock import patch
        def day(n):
            return {"regularMarket":{"startTime":f"2026-01-0{n}T10:00:00Z", "endTime":f"2026-01-0{n}T20:00:00Z"}}
        cal = {"today":day(1), "previousBusinessDay":day(3), "nextBusinessDay":day(2)}
        with patch.dict(c.SESS,cal_at=0,windows=[]), patch.object(c.time,"time",return_value=1000) as clock, \
             patch.object(c,"get",side_effect=[cal,c.TossError("test","stub","offline")]) as request:
            windows = c.sessions()
            self.assertEqual(len(windows),3)
            self.assertEqual(windows,sorted(windows))
            self.assertIs(c.sessions(),windows)
            request.assert_called_once()
            clock.return_value += 22000
            self.assertIs(c.sessions(),windows)
            self.assertIn("offline",c.SESS["error"])


class BrokerHoursTests(unittest.TestCase):
    def test_hours(self):
        from broker import hours as h
        from unittest.mock import patch
        with patch.dict(h.SESS,windows=[(1,3,"preMarket"),(3,6,"regularMarket")]):
            self.assertEqual([h.hours_of(t) for t in (0.9,1,3,6)], [None,2,1,None])


class BrokerUsOrderTests(unittest.TestCase):
    def test_us_order(self):
        from broker.us_order import us_priority
        from markets.heatmap import MAP
        from markets import tape_symbols
        from unittest.mock import patch
        with patch.object(MAP,"data",[{"sym":s,"w":w} for s,w in zip("CAB",[4,1,4])]), patch.object(tape_symbols,"TAPE_STOCKS",["D"]):
            self.assertEqual(us_priority(list("ABCED")),list("EDBCA"))


class BrokerUsPricesTests(unittest.TestCase):
    def test_us_prices(self):
        from broker import us_prices as p
        from unittest.mock import patch
        res = [{"symbol":"ABC.A","timestamp":"2026-01-01T00:00:00Z","lastPrice":12}]
        with patch.object(p, "get",return_value=res) as request, patch.dict(p.US,last={}), patch.object(p, "hours_of",return_value=1):
            self.assertEqual(p.us_rest(["ABC-A","D"]), [("ABC-A",12,1,1767225600000)])
            self.assertEqual(request.call_args.args[1], {"symbols":"ABC.A,D"})
            self.assertEqual(p.US["missing"],1)
            self.assertEqual(p.us_rest(["ABC-A"]), [])


class BrokerUsIdleTests(unittest.TestCase):
    def test_us_idle(self):
        from broker import us_idle as m
        from unittest.mock import patch
        with patch.dict(m.US_WANT,codes={"A":"A"},at=2), patch.dict(m.US,src="x",ws_syms=3,rest_syms=1):
            m.us_idle("idle")
            self.assertEqual([m.US[k] for k in ("mode","src","ws_syms","rest_syms")],["idle","",0,0])
            self.assertEqual(m.US_WANT, {"codes":{}, "at":0})


class BrokerKrOrderTests(unittest.TestCase):
    def test_kr_order(self):
        import kr_map
        from broker import kr_order as m
        from streaming import trades
        from unittest.mock import patch
        with patch.object(m, "WS_MAX", 2), patch.dict(m.KR_ROUTE), patch.dict(m.STREAM,rejected={"000002":"declined"}), \
             patch.object(m.time,"time",return_value=100), patch.dict(trades.FH,seen=99), patch("markets.hours._kr_hours",return_value=True), \
             patch.object(trades,"_watched",return_value=["000001.KS","000002.KS","A"]), patch("kmap.viewers.live_syms",return_value=["000001.KS","000003.KQ","000004.KQ"]):
            self.assertTrue(kr_map.router)
            self.assertEqual(m.kr_wanted(),{"000001":"000001.KS","000003":"000003.KQ"})
            self.assertEqual(m.KR_ROUTE,{"watch":{"000001"},"map":{"000001","000003"}})


class BrokerKrDeliveryTests(unittest.TestCase):
    def test_kr_delivery(self):
        import kr_map
        from broker import kr_delivery as d
        from unittest.mock import patch
        rows = [(f"00000{i}.KS",1,2,3,"t") for i in range(3)]
        with patch.dict(d.KR_ROUTE, map={"000000","000001"},watch={"000001"}), patch("kmap.ticks.push") as push,patch("streaming.trades._emit") as emit:
            self.assertTrue(kr_map.router)
            d._send_kr(rows)
            push.assert_called_once_with(rows[:2])
            emit.assert_called_once_with(rows[1:])


class BrokerKrBufferTests(unittest.TestCase):
    def test_kr_buffer(self):
        from broker import kr_buffer as b
        from unittest.mock import patch
        with patch.object(b.time,"time",return_value=100), patch.dict(b.KR_PEND,A=(1,2,3),B=(4,5,6),clear=True), \
             patch.dict(b.KR_SENT,A=99.5,B=99), patch.object(b,"_send_kr") as send:
            b.kr_flush()
            send.assert_called_once_with([("B",4,5,6,"t")])
            self.assertEqual(set(b.KR_PEND), {"A"})
            b.kr_flush(force=True)
            self.assertEqual(send.call_args.args[0], [("A",1,2,3,"t")])
            self.assertFalse(b.KR_PEND)


class BrokerKrTradeTests(unittest.TestCase):
    def test_kr_trade(self):
        from broker import kr_trade as k
        from unittest.mock import patch
        with patch.dict(k.KR_SENT,A=10), patch.dict(k.KR_PEND,clear=True), patch.object(k.time,"time",side_effect=[10.5,11]), patch.object(k,"_send_kr") as send:
            self.assertTrue(k.accumulate("A",10,1,5))
            send.assert_not_called()
            self.assertTrue(k.accumulate("A",20,2,4))
            send.assert_called_once_with([("A",20,2,9,"t")])
            self.assertFalse(k.KR_PEND)


class BrokerTradeTests(unittest.TestCase):
    def test_trade(self):
        import yahoo_relay
        from broker import trade as t
        from unittest.mock import patch
        with patch.dict(t.US,src="toss-day"), patch.object(t,"hours_of",side_effect=[None,4,4]), patch.object(yahoo_relay,"inject") as inject:
            self.assertFalse(t.emit_trade("us","A",1,2,3))
            self.assertTrue(t.emit_trade("us","A",1,2,3))
            t.US["src"] = ""
            self.assertFalse(t.emit_trade("us","A",1,2,3))
            inject.assert_called_once_with([("A",1,4,2)],"toss-day")


class BrokerEventsTests(unittest.TestCase):
    def test_events(self):
        from broker import events as e
        from unittest.mock import patch
        import json
        with patch.dict(e.STREAMS["us"],trades=0,rejected={}), patch.dict(e.SUBS), patch.object(e,"emit_trade",return_value=True) as send:
            def receive(msg):
                e.on_frame("us", json.dumps(msg), {"A":"X"})
            e.on_frame("us","invalid",{})
            receive({"type":"subscriptions","subscribed":["us:A"],"rejected":[{"target":"us:B","code":"bad"}]})
            self.assertEqual(e.SUBS["us"],{"A"})
            self.assertEqual(e.STREAMS["us"]["rejected"],{"B":"bad"})
            receive({"type":"message","topic":"us:A","data":{"price":0}})
            send.assert_not_called()
            receive({"type":"message","topic":"us:A","data":{"price":"3","timestamp":"1970-01-01T00:00:02Z"}})
            send.assert_called_once_with("us","X",3,2000,0)
            self.assertEqual(e.STREAMS["us"]["trades"],1)
            with self.assertRaises(ConnectionError):
                receive({"type":"error","error":{"code":"server-shutdown"}})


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


class BrokerUsLoopTests(unittest.TestCase):
    def test_us_loop(self):
        from broker import us_loop as u
        from unittest.mock import patch, Mock
        import yahoo_relay as relay
        stop = Mock()
        stop.is_set.side_effect = [False,True]
        rows = [("B",10,4,100000)]
        with patch.object(u, "WS_MAX",1), patch.object(u,"conf",return_value=True), patch.object(u.time,"time",return_value=100), \
             patch.dict(relay.WANTED,{"ABC-A":99,"B":98,"OLD":20,"000001.KS":95},clear=True), patch.object(u,"sessions"), \
             patch.object(u,"session_of",return_value="dayMarket"), patch.object(u,"usage",return_value=0), patch.object(u,"us_priority",side_effect=sorted), \
             patch.dict(u.US_WANT),patch.dict(u.US,rest_at=0),patch.dict(u.STREAMS["us"],state="받는 중",subscribed=1), \
             patch.object(u,"us_rest",return_value=rows) as query, patch.object(relay,"inject") as inject:
            u.us_loop(stop)
            self.assertEqual(u.US_WANT, {"codes":{"ABC.A":"ABC-A"},"at":100})
            query.assert_called_once_with(["B"])
            inject.assert_called_once_with(rows, "toss-day")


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


class BrokerUsageReportTests(unittest.TestCase):
    def test_usage_report(self):
        from broker import usage_report as r, quota
        from unittest.mock import patch
        with patch.dict(quota.GROUPS, clear=True):
            quota.group("SECTOR").update(pause=103.25, seen=10, calls=4)
            report = r.report_groups(100)
            self.assertEqual(report["SECTOR"]["use_per_sec"],8)
            self.assertEqual(report["SECTOR"]["calls"],4)
            self.assertEqual(report["SECTOR"]["paused_sec"],3.2)
            self.assertNotIn("RANKING",report)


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
