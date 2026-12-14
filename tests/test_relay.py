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


class RelayRecoveryTests(unittest.TestCase):
    def test_bad_message_does_not_discard_following_quote(self):
        import base64
        import json
        import math
        import struct
        from unittest.mock import Mock, patch
        from relay import connection, messages, pricing

        def event(price):
            data = b"\x0a\x01X\x15" + struct.pack("<f", price)
            return {"type": "pricing", "message": base64.b64encode(data).decode("ascii")}

        def frame(value):
            payload = json.dumps(value).encode()
            self.assertLess(len(payload), 126)
            return bytes([129, len(payload)]) + payload

        values = [None, False, [], "ignored", 42, {"type": "pricing", "message": None},
                  {"type": "pricing", "message": {}}, event(math.inf), event(math.nan),
                  event(-math.inf), event(0.0), event(2.5)]
        client = connection.Conn()
        with patch.dict(pricing.STATE, seq=40, msgs=3), patch.dict(pricing.LAST, clear=True):
            remaining, partial = messages.consume(Mock(), b"".join(map(frame, values)), [], client.take)
            self.assertEqual((remaining, partial), (b"", []))
            self.assertEqual(pricing.LAST, {"X": [41, 2.5, None, None]})
            self.assertEqual(pricing.STATE["msgs"], 4)


class RelayFailureTests(unittest.TestCase):
    def test_session_retry_closes_both_sockets_and_limits_details(self):
        from unittest.mock import Mock, patch
        from relay import connection, diagnostics

        client = connection.Conn()
        first, second = Mock(), Mock()

        calls = iter([first, second])

        def fail_once():
            current = next(calls, None)
            if current is first:
                client.sock = first
                raise ConnectionError("untrusted response text")
            client.sock = second
            client.alive = False

        with patch.dict(connection.STATE, errors=0, error="", conns=[]), \
                patch.object(client, "session", side_effect=fail_once), \
                patch.object(connection.time, "sleep") as wait:
            client.run()
            state = diagnostics.yrelay_status()
        self.assertEqual(state["errors"], 1)
        self.assertIn("ConnectionError", state["error"])
        self.assertNotIn("untrusted", state["error"])
        self.assertEqual(client.state, "닫힘")
        self.assertIsNone(client.sock)
        first.close.assert_called_once()
        second.close.assert_called_once()
        wait.assert_called_once_with(5)

    def test_only_known_http_codes_are_retained(self):
        from relay.failure import label
        self.assertIn("HTTP 429", label(ConnectionError("웹소켓 연결 거절: HTTP 429")))
        self.assertNotIn("429", label(ConnectionError("웹소켓 연결 거절: HTTP 429 echo")).split(" ", 1)[1])
        error = OSError("untrusted")
        error.code = 503
        self.assertIn("HTTP 503", label(error))
        self.assertNotIn("untrusted", label(error))
