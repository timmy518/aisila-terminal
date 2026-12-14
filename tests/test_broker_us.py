import unittest


class BrokerUsStateTests(unittest.TestCase):
    def test_us_state(self):
        from broker import us_state as u
        self.assertEqual(u.HOURS["dayMarket"],4)
        self.assertEqual(u.HOURS["regularMarket"],1)
        self.assertEqual(set(u.HOURS), set(u.SESSION_KO))
        self.assertTrue(u.RE_US.fullmatch("ABC-A"))
        self.assertFalse(u.RE_US.fullmatch("ABC.A"))
        self.assertEqual(u.US_BATCH,200)


class BrokerCalendarTests(unittest.TestCase):
    def test_calendar(self):
        from broker import calendar as c
        from unittest.mock import patch
        def day(n):
            return {"regularMarket":{"startTime":f"2026-01-0{n}T10:00:00Z", "endTime":f"2026-01-0{n}T20:00:00Z"}}
        cal = {"today":day(1), "previousBusinessDay":day(3), "nextBusinessDay":day(2)}
        with patch.dict(c.SESS,cal_at=0,windows=[]), patch.object(c.time,"time",return_value=1000) as clock, \
             patch.object(c,"get",side_effect=[cal,c.TossError("test","stub","offline")]) as request:
            windows = c.sessions()
            self.assertEqual(len(windows),3)
            self.assertEqual(windows,sorted(windows))
            self.assertIs(c.sessions(),windows)
            request.assert_called_once()
            clock.return_value += 22000
            self.assertIs(c.sessions(),windows)
            self.assertIn("offline",c.SESS["error"])


class BrokerHoursTests(unittest.TestCase):
    def test_hours(self):
        from broker import hours as h
        from unittest.mock import patch
        with patch.dict(h.SESS,windows=[(1,3,"preMarket"),(3,6,"regularMarket")]):
            self.assertEqual([h.hours_of(t) for t in (0.9,1,3,6)], [None,2,1,None])


class BrokerUsOrderTests(unittest.TestCase):
    def test_us_order(self):
        from broker.us_order import us_priority
        from markets.heatmap import MAP
        from markets import tape_symbols
        from unittest.mock import patch
        with patch.object(MAP,"data",[{"sym":s,"w":w} for s,w in zip("CAB",[4,1,4])]), patch.object(tape_symbols,"TAPE_STOCKS",["D"]):
            self.assertEqual(us_priority(list("ABCED")),list("EDBCA"))


class BrokerUsPricesTests(unittest.TestCase):
    def test_us_prices(self):
        from broker import us_prices as p
        from unittest.mock import patch
        res = [{"symbol":"ABC.A","timestamp":"2026-01-01T00:00:00Z","lastPrice":12}]
        with patch.object(p, "get",return_value=res) as request, patch.dict(p.US,last={}), patch.object(p, "hours_of",return_value=1):
            self.assertEqual(p.us_rest(["ABC-A","D"]), [("ABC-A",12,1,1767225600000)])
            self.assertEqual(request.call_args.args[1], {"symbols":"ABC.A,D"})
            self.assertEqual(p.US["missing"],1)
            self.assertEqual(p.us_rest(["ABC-A"]), [])


class BrokerUsIdleTests(unittest.TestCase):
    def test_us_idle(self):
        from broker import us_idle as m
        from unittest.mock import patch
        with patch.dict(m.US_WANT,codes={"A":"A"},at=2), patch.dict(m.US,src="x",ws_syms=3,rest_syms=1):
            m.us_idle("idle")
            self.assertEqual([m.US[k] for k in ("mode","src","ws_syms","rest_syms")],["idle","",0,0])
            self.assertEqual(m.US_WANT, {"codes":{}, "at":0})


class BrokerUsLoopTests(unittest.TestCase):
    def test_us_loop(self):
        from broker import us_loop as u
        from unittest.mock import patch, Mock
        import yahoo_relay as relay
        stop = Mock()
        stop.is_set.side_effect = [False,True]
        rows = [("B",10,4,100000)]
        with patch.object(u, "WS_MAX",1), patch.object(u,"conf",return_value=True), patch.object(u.time,"time",return_value=100), \
             patch.dict(relay.WANTED,{"ABC-A":99,"B":98,"OLD":20,"000001.KS":95},clear=True), patch.object(u,"sessions"), \
             patch.object(u,"session_of",return_value="dayMarket"), patch.object(u,"usage",return_value=0), patch.object(u,"us_priority",side_effect=sorted), \
             patch.dict(u.US_WANT),patch.dict(u.US,rest_at=0),patch.dict(u.STREAMS["us"],state="받는 중",subscribed=1), \
             patch.object(u,"us_rest",return_value=rows) as query, patch.object(relay,"inject") as inject:
            u.us_loop(stop)
            self.assertEqual(u.US_WANT, {"codes":{"ABC.A":"ABC-A"},"at":100})
            query.assert_called_once_with(["B"])
            inject.assert_called_once_with(rows, "toss-day")


class BrokerUsageReportTests(unittest.TestCase):
    def test_usage_report(self):
        from broker import usage_report as r, quota
        from unittest.mock import patch
        with patch.dict(quota.GROUPS, clear=True):
            quota.group("SECTOR").update(pause=103.25, seen=10, calls=4)
            report = r.report_groups(100)
            self.assertEqual(report["SECTOR"]["use_per_sec"],8)
            self.assertEqual(report["SECTOR"]["calls"],4)
            self.assertEqual(report["SECTOR"]["paused_sec"],3.2)
            self.assertNotIn("RANKING",report)
