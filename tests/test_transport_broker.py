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
