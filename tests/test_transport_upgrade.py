import unittest


class UpgradeTests(unittest.TestCase):
    def test_response_split_points(self):
        from unittest.mock import Mock
        from transport.upgrade import response
        head = b"HTTP/1.1 101 Switching\r\nSec-WebSocket-Extensions: PerMessage-Deflate\r\n\r\n"
        for cut in range(1, len(head)):
            sock = Mock()
            sock.recv.side_effect = [head[:cut], head[cut:] + b"early"]
            self.assertEqual(response(sock), ("101", " permessage-deflate", b"early"))

    def test_only_headers_count_toward_the_limit(self):
        from unittest.mock import Mock
        from transport.upgrade import response
        start = b"HTTP/1.1 101 Switching\r\nX: "
        head = start.ljust(65532, b"a")
        sock = Mock()
        sock.recv.side_effect = [head, b"\r\n\r\nfirst"]
        self.assertEqual(response(sock), ("101", "", b"first"))
        for item in (b"", b"x" * 65536, head + b"X\r\n\r\n"):
            sock.recv.side_effect = [item]
            with self.assertRaises(ConnectionError):
                response(sock)

    def test_request_order(self):
        from transport.upgrade import request
        from unittest.mock import patch
        with patch("transport.upgrade.os.urandom", return_value=b"\x00" * 16):
            data = request("example.invalid", "/test", "X-Test: value")
        self.assertTrue(data.startswith(b"GET /test HTTP/1.1\r\nHost: example.invalid\r\n"))
        self.assertTrue(data.endswith(b"Sec-WebSocket-Version: 13\r\nX-Test: value\r\n\r\n"))
