import unittest


class BrokerUpgradeTests(unittest.TestCase):
    def test_timeout_and_early_data(self):
        from broker import socket as wire
        from unittest.mock import patch
        with patch.object(wire.socket, "create_connection"), patch.object(wire.ssl, "create_default_context") as ctx:
            sock = ctx.return_value.wrap_socket.return_value
            sock.recv.side_effect = [TimeoutError(), b"HTTP/1.1 101 OK\r\n\r\n\x81\x01X"]
            with self.assertRaises(TimeoutError):
                wire.WS("sample")
            sock.close.assert_called_once()
            ws = wire.WS("sample")
            self.assertEqual(ws.recv(), "X")
            sock.settimeout.assert_called_once_with(2)
            self.assertNotIn(b"permessage-deflate", sock.sendall.call_args.args[0])
