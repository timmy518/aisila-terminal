import unittest


class BrokerChannelsTests(unittest.TestCase):
    def test_channels(self):
        from broker import channels as c
        self.assertEqual(c.CHANNEL, {"kr":"trade:kr","us":"trade:us"})
        self.assertIs(c.STREAM,c.STREAMS["kr"])
        for store in (c.SUBS,c.DECL,c.STREAMS):
            self.assertIsNot(store["kr"],store["us"])
        self.assertEqual(c.WS_MAX,100)


class BrokerSocketTests(unittest.TestCase):
    def test_socket(self):
        from broker.socket import WS
        from unittest.mock import Mock
        from threading import Lock
        s = WS.__new__(WS)
        s.sock = Mock()
        s.lock, s.parts = Lock(), []
        for n in (1,126,65536):
            s.send(b"x"*n)
            data = s.sock.sendall.call_args.args[0]
            s.buf = data[:-1]
            self.assertIsNone(s._frame())
            s.buf += data[-1:]
            self.assertEqual(s._frame(),(128,1,b"x"*n))
        s.buf = bytes([1,1,65,137,1,1,128,1,66])
        self.assertEqual(s.recv(),"AB")
        self.assertEqual(s.sock.sendall.call_args.args[0][0],138)


class BrokerSubscriptionsTests(unittest.TestCase):
    def test_subscriptions(self):
        from broker import subscriptions as s
        from unittest.mock import patch
        with patch.dict(s.STREAMS["kr"],state="받는 중",last_trade=70), patch.dict(s.STREAMS["us"],rejected={"B":"declined"}), \
             patch.dict(s.SUBS,kr={"A","B"}), patch.dict(s.DECL,kr={"B","C"}), patch.dict(s.US_WANT,at=90,codes={"A":"A","B":"B"}), patch.object(s.time,"time",return_value=100) as now:
            self.assertEqual(s.kr_live_codes(), {"B"})
            self.assertEqual(s.us_wanted(), {"A":"A"})
            now.return_value += 1
            self.assertFalse(s.kr_live_codes())
            self.assertFalse(s.us_wanted())


class BrokerStreamTests(unittest.TestCase):
    def test_stream(self):
        from unittest.mock import patch, Mock
        from broker import stream as s, stream_retry as r
        for code,expected in (("401",1),("403",300)):
            stop = Mock()
            stop.is_set.side_effect = [False,True]
            with patch.object(s,"conf",return_value=True), patch.object(s,"kr_wanted",return_value={"A":"A"}), \
                 patch.dict(r.TOKEN,value="stub"), patch.object(s,"token",return_value="stub"), patch.dict(s.SUBS), \
                 patch.dict(s.DECL), patch.dict(s.STREAMS["kr"]), patch.object(s.random,"uniform",return_value=0), \
                 patch.object(s,"WS", side_effect=r.TossError("stream",code,"offline")):
                s.stream_loop(stop)
                stop.wait.assert_called_once_with(expected)
                self.assertEqual(r.TOKEN["value"],"" if code=="401" else "stub")
                self.assertFalse(s.SUBS["kr"])
                self.assertFalse(s.DECL["kr"])


class BrokerWorkersTests(unittest.TestCase):
    def test_workers(self):
        from broker import workers as w
        from unittest.mock import Mock,patch,call
        group = Mock()
        with patch.dict(w.os.environ,TOSS_THREADS="1"),patch.object(w,"us_loop") as us, patch.object(w,"stream_loop") as stream:
            w.register_workers(group)
            self.assertEqual(group.add.call_args_list,[call("toss-kr",stream,"kr"),call("toss-us",stream,"us"),call("toss-us-rest",us)])
            stream.assert_not_called()
            us.assert_not_called()


class BrokerStreamRetryTests(unittest.TestCase):
    def test_stream_retry(self):
        from broker import stream_retry as m
        from unittest.mock import patch
        with patch.dict(m.TOKEN,value="new",until=302):
            self.assertEqual(m.retry_delay(m.TossError("stream","401","sample"),"old",3),3)
            self.assertEqual((m.TOKEN["value"],m.TOKEN["until"]),("new",302))
            self.assertEqual(m.retry_delay(m.TossError("stream","403","sample"),"new",2),300)
            self.assertEqual(m.retry_delay(TimeoutError(),"new",4),4)
            self.assertEqual(m.retry_delay(m.TossError("stream","401","sample"),"new",1),1)
            self.assertEqual((m.TOKEN["value"],m.TOKEN["until"]),("",0.0))
