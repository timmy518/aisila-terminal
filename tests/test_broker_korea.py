import unittest


class BrokerKrOrderTests(unittest.TestCase):
    def test_kr_order(self):
        import kr_map
        from broker import kr_order as m
        from streaming import trades
        from unittest.mock import patch
        with patch.object(m, "WS_MAX", 2), patch.dict(m.KR_ROUTE), patch.dict(m.STREAM,rejected={"000002":"declined"}), \
             patch.object(m.time,"time",return_value=100), patch.dict(trades.FH,seen=99), patch("markets.hours._kr_hours",return_value=True), \
             patch.object(trades,"_watched",return_value=["000001.KS","000002.KS","A"]), patch("kmap.viewers.live_syms",return_value=["000001.KS","000003.KQ","000004.KQ"]):
            self.assertTrue(kr_map.router)
            self.assertEqual(m.kr_wanted(),{"000001":"000001.KS","000003":"000003.KQ"})
            self.assertEqual(m.KR_ROUTE,{"watch":{"000001"},"map":{"000001","000003"}})


class BrokerKrDeliveryTests(unittest.TestCase):
    def test_kr_delivery(self):
        import kr_map
        from broker import kr_delivery as d
        from unittest.mock import patch
        rows = [(f"00000{i}.KS",1,2,3,"t") for i in range(3)]
        with patch.dict(d.KR_ROUTE, map={"000000","000001"},watch={"000001"}), patch("kmap.ticks.push") as push,patch("streaming.trades._emit") as emit:
            self.assertTrue(kr_map.router)
            d._send_kr(rows)
            push.assert_called_once_with(rows[:2])
            emit.assert_called_once_with(rows[1:])


class BrokerKrBufferTests(unittest.TestCase):
    def test_kr_buffer(self):
        from broker import kr_buffer as b
        from unittest.mock import patch
        with patch.object(b.time,"time",return_value=100), patch.dict(b.KR_PEND,A=(1,2,3),B=(4,5,6),clear=True), \
             patch.dict(b.KR_SENT,A=99.5,B=99), patch.object(b,"_send_kr") as send:
            b.kr_flush()
            send.assert_called_once_with([("B",4,5,6,"t")])
            self.assertEqual(set(b.KR_PEND), {"A"})
            b.kr_flush(force=True)
            self.assertEqual(send.call_args.args[0], [("A",1,2,3,"t")])
            self.assertFalse(b.KR_PEND)


class BrokerKrTradeTests(unittest.TestCase):
    def test_kr_trade(self):
        from broker import kr_trade as k
        from unittest.mock import patch
        with patch.dict(k.KR_SENT,A=10), patch.dict(k.KR_PEND,clear=True), patch.object(k.time,"time",side_effect=[10.5,11]), patch.object(k,"_send_kr") as send:
            self.assertTrue(k.accumulate("A",10,1,5))
            send.assert_not_called()
            self.assertTrue(k.accumulate("A",20,2,4))
            send.assert_called_once_with([("A",20,2,9,"t")])
            self.assertFalse(k.KR_PEND)


class BrokerTradeTests(unittest.TestCase):
    def test_trade(self):
        import yahoo_relay
        from broker import trade as t
        from unittest.mock import patch
        with patch.dict(t.US,src="toss-day"), patch.object(t,"hours_of",side_effect=[None,4,4]), patch.object(yahoo_relay,"inject") as inject:
            self.assertFalse(t.emit_trade("us","A",1,2,3))
            self.assertTrue(t.emit_trade("us","A",1,2,3))
            t.US["src"] = ""
            self.assertFalse(t.emit_trade("us","A",1,2,3))
            inject.assert_called_once_with([("A",1,4,2)],"toss-day")


class BrokerEventsTests(unittest.TestCase):
    def test_events(self):
        from broker import events as e
        from unittest.mock import patch
        import json
        with patch.dict(e.STREAMS["us"],trades=0,rejected={}), patch.dict(e.SUBS), patch.object(e,"emit_trade",return_value=True) as send:
            def receive(msg):
                e.on_frame("us", json.dumps(msg), {"A":"X"})
            e.on_frame("us","invalid",{})
            receive({"type":"subscriptions","subscribed":["us:A"],"rejected":[{"target":"us:B","code":"bad"}]})
            self.assertEqual(e.SUBS["us"],{"A"})
            self.assertEqual(e.STREAMS["us"]["rejected"],{"B":"bad"})
            receive({"type":"message","topic":"us:A","data":{"price":0}})
            send.assert_not_called()
            receive({"type":"message","topic":"us:A","data":{"price":"3","timestamp":"1970-01-01T00:00:02Z"}})
            send.assert_called_once_with("us","X",3,2000,0)
            self.assertEqual(e.STREAMS["us"]["trades"],1)
            with self.assertRaises(ConnectionError):
                receive({"type":"error","error":{"code":"server-shutdown"}})
