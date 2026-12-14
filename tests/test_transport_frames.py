import unittest


class FrameTests(unittest.TestCase):
    def test_masking_and_lengths(self):
        from transport.frames import frame, parse
        from relay import frames as relay
        from unittest.mock import patch
        self.assertIs(frame, relay.frame)
        self.assertIs(parse, relay.parse)
        for n in (0, 1, 125, 126, 127, 65535, 65536):
            payload = bytes(i % 251 for i in range(n))
            with patch("transport.frames.os.urandom", return_value=b"abdc"):
                packet = frame(2, payload)
            expected = n if n < 126 else (126 if n < 65536 else 127)
            self.assertEqual(packet[:2], bytes([0x82, 0x80 | expected]))
            for stop in (*range(min(len(packet), 14)), len(packet) - 1):
                self.assertIsNone(parse(packet[:stop]))
            self.assertEqual(parse(packet + b"next"), (128, 2, payload, len(packet)))

    def test_unmasked_fragment(self):
        from transport.frames import frame, parse
        self.assertEqual(parse(b"\x01\x02hi\x80"), (0, 1, b"hi", 4))
        self.assertEqual(frame(1, b"", compressed=True)[0], 0xc1)
        self.assertEqual(frame(10, b"")[0], 0x8a)
