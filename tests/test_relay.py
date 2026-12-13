import unittest


class RelayProtobufTests(unittest.TestCase):
    def test_protobuf(self):
        from relay.protobuf import decode
        from base64 import b64encode
        from struct import pack
        data = bytes([10, 3]) + b"ABC" + bytes([21]) + pack("<f", 10.25) + bytes([24, 128, 1, 56, 2])
        self.assertEqual(decode(b64encode(data)), {"sym": "ABC", "price": 10.25, "time": 64, "hours": 2})
        self.assertEqual(decode(""), {})
