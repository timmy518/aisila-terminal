import unittest


class BrokerFrameTests(unittest.TestCase):
    def test_resume_after_timeout(self):
        from broker.socket import WS
        from unittest.mock import Mock
        client = WS.__new__(WS)
        client.sock = Mock()
        client.buf, client.parts = b"\x01\x01a\x80\x02b", []
        client.sock.recv.side_effect = [TimeoutError(), b"c\x81\x01d"]
        self.assertIsNone(client.recv())
        self.assertEqual((client.parts, client.buf), ([b"a"], b"\x80\x02b"))
        self.assertEqual(client.recv(), "abc")
        self.assertEqual(client.recv(), "d")
        self.assertEqual(client.buf, b"")


class BrokerShutdownTests(unittest.TestCase):
    def test_close_always_attempts_to_release_socket(self):
        from unittest.mock import Mock
        from broker.socket import WS
        for failure in [None, OSError("closed")]:
            client = object.__new__(WS)
            client.sock, client.send = Mock(), Mock(side_effect=failure)
            client.sock.close.side_effect = failure
            client.close()
            client.send.assert_called_once_with(b"", 8)
            client.sock.close.assert_called_once()
