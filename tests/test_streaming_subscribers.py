import unittest


class StreamingInterestTests(unittest.TestCase):
    def test_interest(self):
        from streaming import interest as m
        from unittest.mock import patch
        with patch.dict(m.FH,want={},kr_tape=0):
            m.watch_symbols(" a ,***,000001.ks"+",A"*27+",OUT","kr",31)
            self.assertEqual(m.FH["want"],{"A":31,"000001.KS":31})
            self.assertEqual(m.FH["kr_tape"],31)
            m.watch_symbols("B","",40)
            self.assertEqual(m.FH["kr_tape"],31)


class StreamingSubscriptionsTests(unittest.TestCase):
    def test_subscriptions(self):
        from streaming import subscriptions as m
        from unittest.mock import patch
        with patch.dict(m.FH,thread=None,bad=m._key_tag("old")),patch.dict(m.POLLERS,{"other":("a",)},clear=True),patch.dict(m.POLL,other={"thread":None}),patch.object(m.threading,"Thread") as create:
            m.start_sources("")
            m.start_sources("old")
            self.assertEqual(create.call_count,1)
            self.assertIsNone(m.FH["thread"])
            m.start_sources("new")
            m.start_sources("new")
            self.assertEqual(create.call_count,2)
            self.assertEqual(create.return_value.start.call_count,2)


class StreamingLongPollTests(unittest.TestCase):
    def test_long_poll(self):
        from streaming import long_poll as m
        from unittest.mock import patch
        with patch.dict(m.FH,seq=3001,waiting=12),patch.object(m.time,"time",return_value=110),m.FH_COND:
            for old in (0,9999,1000):
                self.assertEqual(m.wait_for_trades(old,100),(3001,False))
            self.assertEqual(m.wait_for_trades(1001,100),(1001,True))
            with patch.object(m.FH_COND,"wait",side_effect=RuntimeError("stop")) as wait:
                m.FH["waiting"]=0
                with self.assertRaises(RuntimeError):
                    m.wait_for_trades(3001,100)
                wait.assert_called_once_with(timeout=10)
                self.assertEqual(m.FH["waiting"],0)


class StreamingTradePageTests(unittest.TestCase):
    def test_trade_page(self):
        from streaming import trade_page as m
        from unittest.mock import patch
        with patch.dict(m.FH,trades=[(i,) for i in range(50,1900)]):
            self.assertEqual(m.get_rows(1),[(i,) for i in range(50,1550)])
            self.assertEqual(m.get_rows(1898),[(1899,)])
            self.assertEqual(m.get_rows(1899),[])
            m.FH["trades"]=[]
            self.assertFalse(m.get_rows(0))


class StreamingWatchSnapshotTests(unittest.TestCase):
    def test_watch_snapshot(self):
        from streaming import finnhub_symbols as f, interest, trades
        from unittest.mock import patch
        from threading import Event, Thread
        with patch.dict(f.FH,want={"ZZA":99}), patch.object(f,'TAPE_STOCKS',[]), \
             patch.object(f.time,"time",return_value=100),patch.object(f,"RE_US_TICKER") as matcher:
            reading,added=Event(),Event()
            def watch():
                if reading.wait(5):
                    interest.watch_symbols("ZZB","",100)
                    added.set()
            def match(symbol):
                reading.set()
                self.assertTrue(added.wait(5))
                return True
            matcher.match.side_effect=match
            writer=Thread(target=watch)
            writer.start()
            try:
                self.assertEqual(f._fh_wanted(),{"ZZA"})
            finally:
                reading.set()
                writer.join(5)
            self.assertFalse(writer.is_alive())
            self.assertEqual(f._fh_wanted(),{"ZZA","ZZB"})
            self.assertIn("ZZB",trades._watched())


class StreamingLifecycleTests(unittest.TestCase):
    def test_lifecycle(self):
        from streaming import finnhub as f, polling as p, subscriptions as s, lifecycle as m
        from unittest.mock import patch
        with patch.dict(f.FH,seen=1000,thread=object(),state="받는 중"),patch.object(f.time,"time",return_value=1000), \
             patch.object(f,"_fh_key",side_effect=RuntimeError("local")):
            with self.assertRaises(RuntimeError):
                f._fh_run("demo")
            self.assertIsNone(f.FH["thread"])
        with patch.dict(p.FH,seen=1000),patch.dict(p.POLL["naver"],thread=object()),patch.object(p.time,"time",return_value=1000), \
             patch.object(p,"_poll_gap",side_effect=RuntimeError("local")):
            with self.assertRaises(RuntimeError):
                p._poll_run("naver",*p.POLLERS["naver"])
            self.assertIsNone(p.POLL["naver"]["thread"])
        with patch.dict(s.FH,bad="",thread=None),patch.dict(s.POLLERS,clear=True),patch.object(s.threading,"Thread") as create:
            create.return_value.start.side_effect=[RuntimeError("local"),None]
            with self.assertRaises(RuntimeError):
                s.start_sources("sample")
            self.assertIsNone(s.FH["thread"])
            s.start_sources("sample")
            self.assertEqual(create.return_value.start.call_count,2)
            other=object()
            with m.running(s.FH):
                s.FH["thread"]=other
            self.assertIs(s.FH["thread"],other)
