import unittest


class MapUpgradeTests(unittest.TestCase):
    def test_compression_and_failure(self):
        from transport import websocket as wire
        from unittest.mock import patch
        with patch.object(wire.socket, "create_connection"), patch.object(wire.ssl, "create_default_context") as ctx:
            sock = ctx.return_value.wrap_socket.return_value
            sock.recv.side_effect = [
                b"HTTP/1.1 503 reflected text\r\n\r\n",
                b"HTTP/1.1 101 OK\r\nSec-WebSocket-Extensions: permessage-deflate; server_no_context_takeover\r\n\r\n\x81\x01X",
            ]
            with self.assertRaises(ConnectionError) as failed:
                wire.WebSocket("wss://example.invalid/")
            sock.close.assert_called_once()
            self.assertNotIn("reflected", str(failed.exception))
            self.assertIn("503", str(failed.exception))
            ws = wire.WebSocket("wss://example.invalid/sample?channel=test")
            self.assertTrue(ws.deflate and ws.fresh)
            self.assertEqual(ws.recv(), "X")
            self.assertIn(b"GET /sample?channel=test HTTP/", sock.sendall.call_args.args[0])
