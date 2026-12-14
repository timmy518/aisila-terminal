import unittest


class RelayProtobufTests(unittest.TestCase):
    def test_protobuf(self):
        from relay.protobuf import decode
        from base64 import b64encode
        from struct import pack
        data = bytes([10, 3]) + b"ABC" + bytes([21]) + pack("<f", 10.25) + bytes([24, 128, 1, 56, 2])
        self.assertEqual(decode(b64encode(data)), {"sym": "ABC", "price": 10.25, "time": 64, "hours": 2})
        self.assertEqual(decode(""), {})


class RelayFramesTests(unittest.TestCase):
    def test_frames(self):
        from relay.frames import frame, parse
        for size in [0, 1, 125, 126, 65535, 65536]:
            item = b"a" * size
            packed = frame(1, item)
            self.assertIsNone(parse(packed[:-1]))
            self.assertEqual(parse(packed + b"x"), (128, 1, item, len(packed)))
        self.assertEqual(parse(bytes([130, 1, 65])), (128, 2, b"A", 3))


class RelayMessagesTests(unittest.TestCase):
    def test_messages(self):
        from relay.messages import consume
        from relay.frames import frame,parse
        from unittest.mock import Mock
        sock,take=Mock(),Mock()
        tail=frame(1,b"next")
        buf,parts=consume(sock,bytes([1,1,65])+frame(9,b"hello")+bytes([128,1,66])+tail[:3],[],take)
        self.assertEqual((buf,parts),(tail[:3],[]))
        take.assert_called_once_with(b"AB")
        self.assertEqual(parse(sock.sendall.call_args.args[0])[1:3],(10,b"hello"))
        self.assertEqual(consume(sock,buf+tail[3:],parts,take),(b"",[]))
        take.assert_called_with(b"next")
        with self.assertRaises(ConnectionError):
            consume(sock,frame(8,b""),[],take)


class RelayPricingTests(unittest.TestCase):
    def test_pricing(self):
        from relay import pricing as m
        from unittest.mock import patch
        with patch.dict(m.STATE,seq=40,msgs=0),patch.dict(m.LAST,clear=True),patch.object(m,"decode",side_effect=[{"sym":"A","price":0},{"sym":"A","price":3.1234566,"time":9}]):
            for text in [b"?",b"{}",b'{"type":"pricing"}',b'{"type":"pricing","message":"x"}',b'{"type":"pricing","message":"y"}']:
                m.take_price(text)
            self.assertEqual((m.STATE["seq"],m.STATE["msgs"]),(41,1))
            self.assertEqual(m.LAST,{"A":[41,3.123457,None,9]})


class RelayPrefetchedTests(unittest.TestCase):
    def test_prefetched(self):
        from relay import connection as m
        from relay.frames import frame
        from unittest.mock import patch
        conn=m.Conn()
        with patch.object(m.socket,"create_connection"),patch.object(m.ssl,"create_default_context") as tls, \
             patch.dict(m.STATE),patch.object(conn,"take") as received:
            sock=tls.return_value.wrap_socket.return_value
            sock.recv.side_effect=[b"HTTP/1.1 101 Switching\r\n\r\n"+frame(1,b"first"),b""]
            with self.assertRaises(ConnectionError):
                conn.session()
            received.assert_called_once_with(b"first")
