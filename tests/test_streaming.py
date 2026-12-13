import unittest


class StreamingTradesTests(unittest.TestCase):
    def test_trades(self):
        from broker import kr_delivery as delivery
        from broker.us_order import us_priority
        from streaming import trades as t
        from markets.heatmap import MAP
        from unittest.mock import patch
        with patch.dict(t.FH, seq=0, want={"TESTX": 850, "OLDXX": 600}, trades=[], kr_tape=990), \
             patch.object(t.time, "time", return_value=1000), patch.object(MAP, "data", [{"sym": "THIRD", "w": 4}]), \
             patch.dict(delivery.KR_ROUTE, map=set(), watch=set()):
            self.assertIn("TESTX", t._watched())
            self.assertNotIn("OLDXX", t._watched())
            self.assertIn("005930.KS", t._watched())
            delivery._send_kr([("005930.KS", 7, 10, 1, "t")])
            t._emit([("A", 10, 20, 2, "f")])
            self.assertEqual([row[0] for row in t.FH["trades"]], [1, 2])
            self.assertEqual(us_priority(["THIRD", "AAPL", "FIRST"]), ["FIRST", "AAPL", "THIRD"])


class StreamingFinnhubFilterTests(unittest.TestCase):
    def test_finnhub_filter(self):
        from streaming import finnhub_filter as f
        from unittest.mock import patch
        with patch.dict(f.FH_RECENT, clear=True):
            for _ in range(5):
                self.assertTrue(f._fh_ok("A", 100))
            self.assertFalse(f._fh_ok("A", 110))
            for _ in range(20):
                f._fh_ok("A", 110)
            self.assertTrue(f._fh_ok("A", 110))
            self.assertEqual(len(f.FH_RECENT["A"]), 15)


class StreamingFinnhubSymbolsTests(unittest.TestCase):
    def test_finnhub_symbols(self):
        from streaming import finnhub_symbols as f
        from unittest.mock import patch
        wanted = {"ZZ" + chr(65 + i): 900 + i for i in range(25)}
        with patch.dict(f.FH, want=wanted), patch.object(f.time, "time", return_value=1000):
            selected = f._fh_wanted()
            self.assertTrue(set(f.TAPE_STOCKS).issubset(selected))
            self.assertEqual(len(selected), 50)
            self.assertIn("ZZY", selected)
            self.assertNotIn("ZZA", selected)


class StreamingFinnhubTests(unittest.TestCase):
    def test_finnhub(self):
        from streaming import finnhub as f, finnhub_trades as trades
        from unittest.mock import patch
        import json
        trade = {"type": "trade", "data": [{"s": "ABC.B", "p": 100, "t": 7, "v": 3, "c": [1]}]}
        with patch.dict(f.FH, seen=900, count=0, state="", thread="test"), patch.dict(trades.FH_CODES, clear=True), \
             patch.object(f.time, "time", return_value=1000), patch.object(f, "_fh_key", side_effect=["fake", "fake", "", ""]), \
             patch("transport.websocket.WebSocket") as ws, patch.object(trades, "_emit") as emit, patch.object(trades, "_fh_ok", return_value=True):
            ws.return_value.recv.return_value = json.dumps(trade)
            f._fh_run("fake")
            emit.assert_called_once_with([("ABC-B", 100, 7, 3, "f")])
            self.assertEqual(trades.FH_CODES, {"1": 1})
            ws.return_value.close.assert_called_once()
            self.assertIsNone(f.FH["thread"])


class StreamingGoogleTests(unittest.TestCase):
    def test_google(self):
        from streaming import google as g
        from unittest.mock import patch
        import main
        state = {"last": {}}
        with patch.object(g, "_watched", return_value=["^GSPC"]), patch.object(g, "_g_quotes", return_value=[(g.G_IDS["^GSPC"], 3, 9)]) as query:
            data = g._google_once(state)
            if len(main.app.routes) == 86:
                self.assertEqual(data, [("^GSPC", 3, 9000, 0, "g")])
            else:
                self.assertFalse(data)
                query.assert_not_called()
            self.assertEqual(g._google_once(state), [])


class StreamingNaverTests(unittest.TestCase):
    def test_naver(self):
        from streaming import naver as n
        from unittest.mock import patch
        state, item = {"last": {}}, {"itemCode": "123456", "closePriceRaw": 5, "accumulatedTradingVolumeRaw": 100}
        with patch.object(n, "_watched", return_value=["123456.KS"]), patch.object(n.SESSION, "get") as send:
            send.return_value.json.return_value = {"datas": [item]}
            self.assertEqual(n._naver_once(state)[0][3], 0)
            self.assertEqual(n._naver_once(state), [])
            item["accumulatedTradingVolumeRaw"] = 105
            self.assertEqual(n._naver_once(state)[0][3], 5)
            item["accumulatedTradingVolumeRaw"] = 1
            self.assertEqual(n._naver_once(state)[0][3], 0)


class StreamingPollingTests(unittest.TestCase):
    def test_polling(self):
        from streaming import polling as p
        from unittest.mock import patch
        import main
        self.assertEqual("google" in p.POLLERS, len(main.app.routes) == 86)
        for val, expected in [(0, 0), (0.4, 1), ("invalid", 2), (4, 4)]:
            with patch.object(p, "settings", return_value={"gap": val}):
                self.assertEqual(p._poll_gap("gap"), expected)
        with patch.dict(p.FH, seen=0), patch.dict(p.POLL["naver"], thread="old", state="받는 중"):
            p._poll_run("naver", *p.POLLERS["naver"])
            self.assertIsNone(p.POLL["naver"]["thread"])


class StreamingRoutesTests(unittest.TestCase):
    def test_routes(self):
        from streaming import routes as r
        from unittest.mock import patch
        rows = [(1, "X", 2, 100, 1, "f"), (2, "A", 3, 200, 4, "f")]
        with patch.dict(r.FH, want={}, seq=2, trades=rows, waiting=0), patch.dict("streaming.subscriptions.POLLERS", clear=True), \
             patch.object(r, "_fh_key", return_value=""), patch.object(r.time, "sleep"):
            out = r.get_trades(after=1, syms="A,123456.KS,***")
            self.assertEqual(out["rows"], [list(rows[-1][1:])])
            self.assertEqual(out["seq"], 2)
            self.assertEqual(set(r.FH["want"]), {"A", "123456.KS"})
            self.assertEqual(r.FH["waiting"], 0)


class StreamingDelayTests(unittest.TestCase):
    def test_delay(self):
        from streaming.delay import _yahoo_delay
        meta = {"instrumentType": "FUTURE", "regularMarketTime": 700,
                "currentTradingPeriod": {"pre": {"start": 1}, "post": {"end": 1100}}}
        self.assertEqual(_yahoo_delay(meta, 1000), (5, True))
        self.assertEqual(_yahoo_delay(meta, 1200), (10, False))
        self.assertEqual(_yahoo_delay(dict(meta, symbol="^KS11"), 1000), (0, True))
        self.assertEqual(_yahoo_delay({}, 1000), (15, False))


class StreamingOhlcTests(unittest.TestCase):
    def test_ohlc(self):
        from streaming.ohlc import candle_rows
        q = {"open": [1, 2], "high": [2, None], "low": [1, 1], "close": [2, 2]}
        self.assertEqual(candle_rows({"timestamp": [1, 2], "indicators": {"quote": [q]}}), [[1, 1, 2, 1, 2, 0]])
        self.assertEqual(candle_rows({}), [])


class StreamingAggregateTests(unittest.TestCase):
    def test_aggregate(self):
        from streaming.aggregate import four_hour_bars
        rows = [[120, 3, 4, 2, 3, 10], [14399, 3, 6, 1, 5, 12], [14400, 5, 7, 4, 6, 2]]
        self.assertEqual(four_hour_bars(rows), [[0, 3, 6, 1, 5, 22], [14400, 5, 7, 4, 6, 2]])
        self.assertEqual(rows[0][0], 120)


class StreamingCandlesTests(unittest.TestCase):
    def test_candles(self):
        from streaming import candles as c
        from unittest.mock import patch
        from fastapi import HTTPException
        q = {k: [2] for k in ["open", "high", "low", "close"]}
        bar = {"meta": {"shortName": "A  B"}, "timestamp": [1], "indicators": {"quote": [q]}}
        with patch.dict(c.CANDLES, clear=True), patch.object(c.SESSION, "get") as get:
            res = get.return_value
            res.status_code = 200
            res.json.side_effect = [{"chart": {"result": [{"meta": {}}]}}, {"chart": {"result": [bar]}}]
            data = c.get_candles("abc", "240")
            self.assertEqual((data["sym"], data["tf"], data["name"]), ("ABC", "D", "A B"))
            self.assertEqual(c.get_candles("ABC", "D"), data)
            self.assertEqual(get.call_count, 2)
            for sym, tf in [("bad/sym", "D"), ("ABC", "invalid")]:
                with self.assertRaises(HTTPException):
                    c.get_candles(sym, tf)


class StreamingStatusTests(unittest.TestCase):
    def test_status(self):
        from streaming import status as s
        from unittest.mock import patch
        with patch.dict(s.FH, seen=920, seq=13, count=14), patch.dict(s.FH_CODES, {str(i): i for i in range(20)}, clear=True), \
             patch.object(s, "_fh_wanted", return_value=["A"]), patch.object(s.secret_vault, "has_secret", return_value=False):
            data = s.stream_status(1000)["실시간시세"]
            self.assertEqual(data["last_request_sec"], 80)
            self.assertEqual(data["queued"], 13)
            self.assertEqual(list(data["finnhub"]["codes"]), [str(i) for i in range(19, 7, -1)])
            self.assertEqual(set(data["naver"]), {"state", "count", "polls", "fails"})


class StreamingFinnhubDiagnosticsTests(unittest.TestCase):
    def test_finnhub_diagnostics(self):
        from streaming import finnhub as f, status, routes
        from unittest.mock import patch
        from urllib.parse import quote
        import json
        sample="demo value/with?query"
        for error in ("reply","401","403"):
            with self.subTest(error=error), \
                 patch.dict(f.FH,seen=1000,state="",thread="stub",bad="",want={},seq=2,trades=[(2,"DEMO",50,1,2,"f")],waiting=0), \
                 patch.object(f.time,"time",return_value=1000),patch.object(f,"_fh_key",side_effect=[sample,sample,None,None]), \
                 patch("transport.websocket.WebSocket") as ws,patch.object(routes,"_fh_key",return_value=sample) as key, \
                 patch.dict("streaming.subscriptions.POLLERS",clear=True),patch.object(routes.time,"sleep"),patch("streaming.subscriptions.threading.Thread") as spawn, \
                 patch.object(status.secret_vault,"has_secret",return_value=True):
                ws.return_value.recv.return_value=json.dumps({"type":"error","msg":sample+" "+quote(sample,safe="")})
                if error!="reply":ws.side_effect=ConnectionError(error)
                f._fh_run(sample)
                self.assertNotEqual(f.FH["bad"],sample)
                snapshot=status.stream_status(1000)
                trades=routes.get_trades(after=1)
                self.assertNotIn("demo",str((snapshot,trades)))
                self.assertEqual(spawn.called,error=="reply")
                if error!="reply":
                    self.assertEqual(f.FH["bad"],f._key_tag(sample))
                    key.return_value="new value"
                    routes.get_trades(after=1)
                    spawn.return_value.start.assert_called_once_with()


class StreamingFinnhubSubscriptionsTests(unittest.TestCase):
    def test_finnhub_subscriptions(self):
        from streaming import finnhub_subscriptions as m
        from unittest.mock import Mock,patch
        import json
        ws=Mock()
        with patch.object(m,"_fh_wanted",return_value={"A","B-C"}):
            on=m.update_symbols(ws,{"A","D-E"})
            self.assertEqual(on,{"A","B-C"})
            m.update_symbols(ws,on)
            self.assertEqual([json.loads(i.args[0]) for i in ws.send.call_args_list],[{"type":"subscribe","symbol":"B.C"},{"type":"unsubscribe","symbol":"D.E"}])


class StreamingFinnhubHeartbeatTests(unittest.TestCase):
    def test_finnhub_heartbeat(self):
        from streaming import finnhub_heartbeat as m
        from unittest.mock import Mock,patch
        ws=Mock(at=10)
        with patch.object(m.time,"time",return_value=40) as clock:
            self.assertEqual(m.check_idle(ws,0),0)
            ws.send.assert_not_called()
            clock.return_value=41
            self.assertEqual(m.check_idle(ws,0),41)
            clock.return_value=60
            self.assertEqual(m.check_idle(ws,41),41)
            ws.send.assert_called_once_with(b"",9)
            clock.return_value=101
            with self.assertRaises(ConnectionError):
                m.check_idle(ws,41)


class StreamingFinnhubTradesTests(unittest.TestCase):
    def test_finnhub_trades(self):
        from streaming import finnhub_trades as m
        from unittest.mock import patch
        with patch.dict(m.FH,count=0,dropped=0),patch.dict(m.FH_CODES,clear=True),patch.object(m,"_emit") as emit,patch.object(m,"_fh_ok",side_effect=[True,False]):
            m.accept_trades({"data":[{"s":"X.Y","p":10,"c":[1,3]},{"s":"B","p":0},{"s":"C","p":7,"c":[3]}]})
            self.assertEqual((m.FH["count"],m.FH["dropped"],m.FH_CODES),(3,2,{"1":1,"3":2}))
            emit.assert_called_once_with([("X-Y",10,None,0,"f")])


class StreamingInterestTests(unittest.TestCase):
    def test_interest(self):
        from streaming import interest as m
        from unittest.mock import patch
        with patch.dict(m.FH,want={},kr_tape=0):
            m.watch_symbols(" a ,***,000001.ks"+",A"*27+",OUT","kr",31)
            self.assertEqual(m.FH["want"],{"A":31,"000001.KS":31})
            self.assertEqual(m.FH["kr_tape"],31)
            m.watch_symbols("B","",40)
            self.assertEqual(m.FH["kr_tape"],31)


class StreamingSubscriptionsTests(unittest.TestCase):
    def test_subscriptions(self):
        from streaming import subscriptions as m
        from unittest.mock import patch
        with patch.dict(m.FH,thread=None,bad=m._key_tag("old")),patch.dict(m.POLLERS,{"other":("a",)},clear=True),patch.dict(m.POLL,other={"thread":None}),patch.object(m.threading,"Thread") as create:
            m.start_sources("")
            m.start_sources("old")
            self.assertEqual(create.call_count,1)
            self.assertIsNone(m.FH["thread"])
            m.start_sources("new")
            m.start_sources("new")
            self.assertEqual(create.call_count,2)
            self.assertEqual(create.return_value.start.call_count,2)


class StreamingLongPollTests(unittest.TestCase):
    def test_long_poll(self):
        from streaming import long_poll as m
        from unittest.mock import patch
        with patch.dict(m.FH,seq=3001,waiting=12),patch.object(m.time,"time",return_value=110),m.FH_COND:
            for old in (0,9999,1000):
                self.assertEqual(m.wait_for_trades(old,100),(3001,False))
            self.assertEqual(m.wait_for_trades(1001,100),(1001,True))
            with patch.object(m.FH_COND,"wait",side_effect=RuntimeError("stop")) as wait:
                m.FH["waiting"]=0
                with self.assertRaises(RuntimeError):
                    m.wait_for_trades(3001,100)
                wait.assert_called_once_with(timeout=10)
                self.assertEqual(m.FH["waiting"],0)


class StreamingTradePageTests(unittest.TestCase):
    def test_trade_page(self):
        from streaming import trade_page as m
        from unittest.mock import patch
        with patch.dict(m.FH,trades=[(i,) for i in range(50,1900)]):
            self.assertEqual(m.get_rows(1),[(i,) for i in range(50,1550)])
            self.assertEqual(m.get_rows(1898),[(1899,)])
            self.assertEqual(m.get_rows(1899),[])
            m.FH["trades"]=[]
            self.assertFalse(m.get_rows(0))


class StreamingWatchSnapshotTests(unittest.TestCase):
    def test_watch_snapshot(self):
        from streaming import finnhub_symbols as f, interest, trades
        from unittest.mock import patch
        from threading import Event, Thread
        with patch.dict(f.FH,want={"ZZA":99}), patch.object(f,'TAPE_STOCKS',[]), \
             patch.object(f.time,"time",return_value=100),patch.object(f,"RE_US_TICKER") as matcher:
            reading,added=Event(),Event()
            def watch():
                if reading.wait(5):
                    interest.watch_symbols("ZZB","",100)
                    added.set()
            def match(symbol):
                reading.set()
                self.assertTrue(added.wait(5))
                return True
            matcher.match.side_effect=match
            writer=Thread(target=watch)
            writer.start()
            try:
                self.assertEqual(f._fh_wanted(),{"ZZA"})
            finally:
                reading.set()
                writer.join(5)
            self.assertFalse(writer.is_alive())
            self.assertEqual(f._fh_wanted(),{"ZZA","ZZB"})
            self.assertIn("ZZB",trades._watched())


class StreamingLifecycleTests(unittest.TestCase):
    def test_lifecycle(self):
        from streaming import finnhub as f, polling as p, subscriptions as s, lifecycle as m
        from unittest.mock import patch
        with patch.dict(f.FH,seen=1000,thread=object(),state="받는 중"),patch.object(f.time,"time",return_value=1000), \
             patch.object(f,"_fh_key",side_effect=RuntimeError("local")):
            with self.assertRaises(RuntimeError):
                f._fh_run("demo")
            self.assertIsNone(f.FH["thread"])
        with patch.dict(p.FH,seen=1000),patch.dict(p.POLL["naver"],thread=object()),patch.object(p.time,"time",return_value=1000), \
             patch.object(p,"_poll_gap",side_effect=RuntimeError("local")):
            with self.assertRaises(RuntimeError):
                p._poll_run("naver",*p.POLLERS["naver"])
            self.assertIsNone(p.POLL["naver"]["thread"])
        with patch.dict(s.FH,bad="",thread=None),patch.dict(s.POLLERS,clear=True),patch.object(s.threading,"Thread") as create:
            create.return_value.start.side_effect=[RuntimeError("local"),None]
            with self.assertRaises(RuntimeError):
                s.start_sources("sample")
            self.assertIsNone(s.FH["thread"])
            s.start_sources("sample")
            self.assertEqual(create.return_value.start.call_count,2)
            other=object()
            with m.running(s.FH):
                s.FH["thread"]=other
            self.assertIs(s.FH["thread"],other)
