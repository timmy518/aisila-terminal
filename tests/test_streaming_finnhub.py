import unittest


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
