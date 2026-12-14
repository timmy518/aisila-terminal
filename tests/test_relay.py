import unittest


class RelayStateTests(unittest.TestCase):
    def test_state(self):
        from relay import state as s
        import yahoo_relay as relay
        self.assertIs(s.LOCK, relay.LOCK)
        self.assertIs(s.WANTED, relay.WANTED)
        self.assertIn("seq", s.STATE)
        self.assertIn("exch", s.GOOGLE)


class RelaySessionsTests(unittest.TestCase):
    def test_sessions(self):
        from relay.sessions import ny_regular
        from datetime import datetime, timezone
        for m, day, hour in [(1, 5, 14), (7, 6, 13)]:
            start = datetime(2026, m, day, hour, 30, tzinfo=timezone.utc).timestamp()
            self.assertFalse(ny_regular(start - 1))
            self.assertTrue(ny_regular(start))
            self.assertTrue(ny_regular(start + 23400 - 1))
            self.assertFalse(ny_regular(start + 23400))
            self.assertFalse(ny_regular(start - 86400))


class RelaySupplementTests(unittest.TestCase):
    def test_supplement(self):
        from relay import supplement as s
        from unittest.mock import patch
        with patch.dict(s.STATE, seq=4), patch.dict(s.EXTRA, clear=True), patch.dict(s.LAST, clear=True), \
             patch.object(s.time, "time", return_value=100) as clock:
            s.inject([("A", 1.1234566, 2, 102)], "toss-fb")
            self.assertEqual(s.LAST["A"], [5, 1.123457, 2, 102])
            self.assertTrue(s.toss_covering())
            clock.return_value = 115
            self.assertFalse(s.toss_covering())


class RelayLimitsTests(unittest.TestCase):
    def test_limits(self):
        from relay import limits as l
        self.assertEqual((l.PER_CONN, l.IDLE, l.MAX_SYMS), (100, 60, 900))
        self.assertEqual((l.GOOGLE_EVERY, l.GOOGLE_AFTER, l.GOOGLE_PAIRS), (5, 20, 300))


class RelayAvailabilityTests(unittest.TestCase):
    def test_availability(self):
        from relay import availability as a
        from unittest.mock import patch
        with patch.dict(a.STATE, started=0, open_at=0), patch.object(a.time, "time", return_value=100):
            self.assertFalse(a.yahoo_down())
            a.STATE["started"] = 80
            self.assertFalse(a.yahoo_down())
            a.STATE["started"] -= 1
            self.assertTrue(a.yahoo_down())
            a.STATE["open_at"] = 98
            self.assertFalse(a.yahoo_down())


class RelayConnectionTests(unittest.TestCase):
    def test_connection(self):
        from relay.connection import Conn
        a, b = Conn(), Conn()
        self.assertFalse(a.is_alive())
        a.pending.append("ABC")
        self.assertFalse(b.pending)
        self.assertTrue(a.daemon)
        self.assertIsNone(a.sock)


class RelaySubscriptionsTests(unittest.TestCase):
    def test_subscriptions(self):
        from relay import subscriptions as s
        from unittest.mock import patch
        with patch.dict(s.WANTED, clear=True), patch.dict(s.STATE, conns=[]), patch.object(s.Conn, "start") as start, \
             patch.object(s, "PER_CONN", 2), patch.object(s, "MAX_SYMS", 3):
            s.want(["A", "B", "B", "C", "D"])
            self.assertEqual([c.syms for c in s.STATE["conns"]], [["A", "B"], ["C"]])
            s.STATE["conns"][0].alive = False
            s.want(["A", "C"])
            self.assertEqual([c.syms for c in s.STATE["conns"]], [["C", "A"]])
            self.assertEqual(start.call_count, 2)


class RelayBatchTests(unittest.TestCase):
    def test_batch(self):
        from relay import batch as b
        from unittest.mock import patch
        import main
        import json
        data = [None, ["A.B", "XX"], None, None, None, [12]] + [None] * 10 + [[15]]
        body = json.dumps([[None, None, json.dumps([[data]])]]).encode()
        with patch("urllib.request.urlopen") as send:
            send.return_value.__enter__.return_value.read.return_value = body
            enabled = len(main.app.routes) == 86
            self.assertEqual(b.google_ask([["A.B", "XX"]]), [("A-B", "XX", 12, 15)] if enabled else [])
            self.assertEqual(send.call_count, int(enabled))


class RelayFallbackTests(unittest.TestCase):
    def test_fallback(self):
        from relay import fallback as f
        from unittest.mock import patch
        from pathlib import Path
        import secret_vault
        self.assertEqual(Path(f.EXCH_FILE).parent, Path(secret_vault.data_dir()))
        with patch.object(f, "yahoo_down", return_value=False), patch.object(f, "google_ask") as send, \
             patch.dict(f.GOOGLE, exch={}, thread=None):
            f.google_loop()
            send.assert_not_called()


class RelayQuotesTests(unittest.TestCase):
    def test_quotes(self):
        from relay import quotes as q
        from unittest.mock import patch
        from fastapi import HTTPException
        with patch.object(q, "want") as want, patch.object(q, "yahoo_down", return_value=False), \
             patch.dict(q.STATE, seq=7, conns=[]), patch.object(q, "LAST", {"A": [7, 2, 3, 4]}), \
             patch.object(q.NEWS, "wait") as wait, patch.dict(q.EXTRA, clear=True):
            with self.assertRaises(HTTPException):
                q.yrelay(syms="!")
            result = q.yrelay(after=20, syms="a,A,!,,b")
            want.assert_called_once_with(["A", "B"])
            self.assertEqual((result["seq"], result["rows"]), (7, [["A", 2, 3, 4]]))
            self.assertEqual(q.yrelay(after=7, syms="a", wait=12)["rows"], [])
            wait.assert_called_once_with(timeout=3.0)


class RelayDiagnosticsTests(unittest.TestCase):
    def test_diagnostics(self):
        from relay import diagnostics as d
        from types import SimpleNamespace
        from unittest.mock import patch
        conns = [SimpleNamespace(alive=False), SimpleNamespace(alive=True, syms=["A"], used=100, state="test")]
        with patch.dict(d.STATE, conns=conns), patch.object(d, "EXTRA", {"other": [101, 2]}), patch.object(d.time, "time", return_value=105):
            report = d.yrelay_status()
            self.assertEqual(report["conns"], [{"syms": 1, "state": "test", "idle_s": 5}])
            self.assertEqual(report["extra"], {"other": {"last_sec": 4, "rows": 2}})


class RelayMountTests(unittest.TestCase):
    def test_mount(self):
        import yahoo_relay as y
        from relay import availability, state, supplement
        self.assertIs(y.LOCK, state.LOCK)
        self.assertIs(y.WANTED, state.WANTED)
        self.assertIs(y.yahoo_down, availability.yahoo_down)
        self.assertIs(y.inject, supplement.inject)
        self.assertEqual([r.path for r in y.router.routes], ["/api/mkt/yrelay", "/api/mkt/yrelay/status"])


class RelayUpgradeTests(unittest.TestCase):
    def test_upgrade(self):
        from relay.upgrade import upgrade
        from unittest.mock import Mock
        sock=Mock()
        sock.recv.side_effect=[b"HTTP/1.1 10",b"1 Switching\r\n\r",b"\nnext"]
        self.assertEqual(upgrade(sock,"example.invalid","/stream"),b"next")
        self.assertIn(b"GET /stream HTTP/1.1\r\nHost: example.invalid",sock.sendall.call_args.args[0])
        for piece in [b"",b"HTTP/1.1 400\r\n\r\n",b"X"*65537]:
            sock.recv.side_effect=[piece]
            with self.assertRaises(ConnectionError):
                upgrade(sock,"example.invalid","/")


class RelayExchangeLookupTests(unittest.TestCase):
    def test_exchange_lookup(self):
        from relay import exchange_lookup as m
        from unittest.mock import Mock, patch
        query=Mock(return_value=[("X-Y","NYSE",10,0)])
        exch={"A":"NASDAQ"}
        with patch.object(m.time,"sleep") as pause:
            first=m.find_exchanges(["A","X-Y","C"],exch,query)
            self.assertEqual(first,["X-Y","C"])
            self.assertEqual(exch,{"A":"NASDAQ","X-Y":"NYSE","C":""})
            self.assertEqual(m.find_exchanges(["C"],exch,query),[])
            query.assert_called_once_with([["X.Y","NASDAQ"],["X.Y","NYSE"],["C","NASDAQ"],["C","NYSE"]])
            pause.assert_called_once_with(1)


class RelaySupplementalRowsTests(unittest.TestCase):
    def test_supplemental_rows(self):
        from relay import supplemental_rows as m
        from unittest.mock import patch
        with patch.dict(m.STATE,seq=3),patch.dict(m.GOOGLE,rows=0),patch.dict(m.LAST,clear=True):
            m.publish_rows([("A","NYSE",5,6),("X","NYSE",0,3)],True,19)
            self.assertEqual(m.LAST,{"A":[4,5,1,19]})
            m.publish_rows([("A","NYSE",5,6),("B","NASDAQ",4,None)],False,20)
            self.assertEqual(m.LAST,{"A":[5,6,2,20],"B":[6,4,1,20]})
            self.assertEqual(m.GOOGLE["rows"],4)


class RelayExchangeCacheTests(unittest.TestCase):
    def test_exchange_cache(self):
        from relay import exchange_cache as m
        from pathlib import Path
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder,"sub","map.json")
            self.assertEqual(m.load_cache(str(path)),{})
            m.save_cache(str(path),{"B":"NYSE","X":""})
            self.assertEqual(m.load_cache(str(path)),{"B":"NYSE","X":""})
            self.assertFalse(Path(str(path)+".tmp").exists())
            path.write_text("{",encoding="utf-8")
            self.assertEqual(m.load_cache(str(path)),{})
