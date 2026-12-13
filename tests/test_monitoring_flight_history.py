import unittest


class MonitoringAviationHistoryTests(unittest.TestCase):
    def test_history(self):
        from monitoring.aviation import history as h
        from unittest.mock import patch
        with patch.object(h.requests, "get") as send:
            send.return_value.status_code = 200
            send.return_value.json.return_value = {"timestamp": 3, "trace": [[0, None], [2, 1, 2, 3]]}
            self.assertEqual(h._trace_day("sample", 0), [(5, 1, 2, 3, 0, "")])
            send.return_value.status_code = 404
            self.assertEqual(h._trace_day("sample", 1), [])


class MonitoringAviationLegSummariesTests(unittest.TestCase):
    def test_leg_summaries(self):
        from monitoring.aviation import leg_summaries as m
        from unittest.mock import patch
        legs=[{"start":1,"path":[[1,2]]},{"start":2}]
        with patch.object(m,"past_legs",return_value=legs) as query:
            self.assertEqual(m.leg_summaries("123abc"),{"flights":[{"start":1},{"start":2}]})
            query.assert_called_once_with("123abc")
            self.assertIn("path",legs[0])


class MonitoringAviationHistoryPointsTests(unittest.TestCase):
    def test_history_points(self):
        from monitoring.aviation.history_points import ordered_points
        self.assertEqual(ordered_points([[(2,"B"),(1.8,"skip")],[],[(1.1,"first"),(3,"C")]]),[(1.1,"first"),(2,"B"),(3,"C")])
        self.assertEqual(ordered_points([]),[])


class MonitoringAviationHistoryIntervalsTests(unittest.TestCase):
    def test_history_intervals(self):
        from monitoring.aviation.history_intervals import split_intervals
        a,b,c,d=[(t,1,2,3,flag) for t,flag in [(1,0),(1801,0),(3602,0),(3603,2)]]
        self.assertEqual(split_intervals([a,b,c,d]),[[a,b],[c],[d]])
        self.assertEqual(split_intervals([]),[])


class MonitoringAviationHistoryAltitudeTests(unittest.TestCase):
    def test_history_altitude(self):
        from monitoring.aviation.history_altitude import low
        for v,result in [("ground",True),(5999,True),(6000,False),("unknown",False),(None,False)]:
            self.assertEqual(low((0,0,0,v)),result)


class MonitoringAviationHistoryJoinTests(unittest.TestCase):
    def test_history_join(self):
        from monitoring.aviation.history_join import join_intervals
        a,b,c,d=[(n,1,2,alt,0,label) for n,alt,label in [(1,6500,"A"),(2,6500,"A"),(3,6500,"B"),(4,"ground","B")]]
        legs=[[a],[b],[c],[d]]
        self.assertEqual(join_intervals(legs),[[a,b],[c],[d]])
        self.assertEqual(legs,[[a],[b],[c],[d]])


class MonitoringAviationHistorySummaryTests(unittest.TestCase):
    def test_history_summary(self):
        from monitoring.aviation import history_summary as m
        from unittest.mock import patch
        legs=[[(k*1000+50*i,1,2,1200,0,"A") for i in range(8)] for k in range(32)]
        with patch.object(m,"_near_airport",return_value="ABC"),patch.object(m.time,"time",return_value=32000):
            self.assertEqual(m.summarize_intervals([legs[0][:4]]),[])
            data=m.summarize_intervals(legs)
            self.assertEqual(len(data),30)
            self.assertEqual((data[0]["start"],data[-1]["start"]),(31000,2000))
            self.assertEqual((data[0]["from"],data[0]["to"]),("ABC","ABC"))
