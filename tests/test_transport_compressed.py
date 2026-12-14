import unittest


class CompressedFrameTests(unittest.TestCase):
    def test_compressed_text_and_ping(self):
        from transport.websocket import WebSocket
        from transport.frames import parse
        from unittest.mock import Mock
        client = WebSocket.__new__(WebSocket)
        client.sock = Mock()
        client.deflate = client.fresh = True
        client.send("테스트")
        packet = client.sock.sendall.call_args.args[0]
        self.assertEqual(packet[0], 0xc1)
        client.buf = b"\x89\x01A" + packet + b"\x88\x00"
        self.assertEqual(client.recv(), "테스트")
        pong = client.sock.sendall.call_args.args[0]
        self.assertEqual(pong[0], 0x8a)
        self.assertEqual(parse(pong)[1:3], (10, b"A"))
        self.assertIsNone(client.recv())

    def test_resume_during_extended_length(self):
        from transport.websocket import WebSocket
        from unittest.mock import Mock
        client = WebSocket.__new__(WebSocket)
        client.sock, client.buf = Mock(), b"\x81\x7e\x00"
        client.sock.recv.side_effect = [TimeoutError(), b"\x7e" + b"z" * 126]
        with self.assertRaises(TimeoutError):
            client.recv()
        self.assertEqual(client.buf, b"\x81\x7e\x00")
        self.assertEqual(client.recv(), "z" * 126)
