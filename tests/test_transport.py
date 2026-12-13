import unittest


class TransportWebsocketTests(unittest.TestCase):
    def test_websocket(self):
        from transport.websocket import WebSocket
        ws = WebSocket.__new__(WebSocket)
        ws.buf = b"\x01\x02ab\x80\x02cd\x88\x00"
        self.assertEqual(ws.recv(), "abcd")
        self.assertIsNone(ws.recv())
