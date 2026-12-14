import unittest

from monitor_fixture import _monitor_code


class SeismicMonitorHistoryTests(unittest.TestCase):
    def test_history(self):
        if not _monitor_code(self, "history"):
            return
        from seismic.monitor import history as m
        self.assertEqual(m.HIST.maxlen,12)
        self.assertIn("cur",m.EVENT)
        self.assertIsNot(m.SHAKE,m.EVENT)


class SeismicMonitorRisingTests(unittest.TestCase):
    def test_rising(self):
        if not _monitor_code(self, "rising"):
            return
        from seismic.monitor.rising import rising_stations
        hist=[(n,[-1.5,0,None,0,-1.6,0]) for n in range(3)]+[(n,[5]*6) for n in range(3,6)]
        vals=[-0.5,1,5,None,-0.6,0.99]
        self.assertEqual(rising_stations(hist[:5],vals),[])
        self.assertEqual(rising_stations(hist,vals),[0,1])
        self.assertEqual(rising_stations([(0,[0]*6)]*3+hist,vals),[0,1,2])


class SeismicMonitorClustersTests(unittest.TestCase):
    def test_clusters(self):
        if not _monitor_code(self, "clusters"):
            return
        from seismic.monitor.clusters import largest_cluster
        near=[[1],[0,2],[1],[4],[3,5],[4]]
        values=[1,3,2,6,4,2]
        self.assertIsNone(largest_cluster([0,1],near,values))
        self.assertEqual(sorted(largest_cluster([0,1,2],near,values)),[0,1,2])
        self.assertEqual(sorted(largest_cluster(list(range(6)),near,values)),[3,4,5])


class SeismicMonitorEventTests(unittest.TestCase):
    def test_event(self):
        if not _monitor_code(self, "event"):
            return
        from seismic.monitor.event import update_event
        from seismic.monitor.times import parse
        a,b="20250101000000","20250101000001"
        lst=[[None]*4+[35,138],[None]*4+[36,139],[None]*4+[35,139],[None]*4+[37,140],[None]*4+[39,145]]
        one=update_event(a,parse(a),None,[0,1,2],[4,2,3,1,1],lst)
        two=update_event(b,parse(b),one,[0,2,3],[2,1,1,1,1],lst)
        self.assertEqual((two["id"],two["bbox"],two["now"],two["level"]),(a,[138,35,140,37],2,4))
        three=update_event(b,parse(b),two,[2,3,4],[1,1,1,1,5],lst)
        self.assertEqual(three["id"],b)
        self.assertEqual(three["first"],[145,39])


class SeismicMonitorDetectionTests(unittest.TestCase):
    def test_detection(self):
        if not _monitor_code(self, "detection"):
            return
        from seismic.monitor import detection as m
        from unittest.mock import patch
        lst=[[None]*4+[35,138]]*3
        with patch.dict(m.PTS,list=lst,near=[[1,2],[0,2],[0,1]]),patch.dict(m.EVENT,cur=None),patch.object(m,"HIST",[(n,[0,0,0]) for n in range(6)]):
            event,rising=m.detect("20250101000000",[2,1,3])
            self.assertEqual(rising,[0,1,2])
            self.assertTrue(event["active"])
            self.assertEqual(event["top"][0],[2,3])
            self.assertFalse(m.detect("20250101000006",[0,0,0])[0]["active"])
            self.assertEqual(m.detect("20250101000301",[0,0,0]),(None,[]))
            self.assertIsNone(m.EVENT["cur"])


class SeismicMonitorSummaryTests(unittest.TestCase):
    def test_summary(self):
        if not _monitor_code(self, "summary"):
            return
        from seismic.monitor.summary import frame_summary
        value=frame_summary("t",[0.49,0.5,-0.1,None,0.8],[2],None)
        self.assertEqual((value["max"],value["n1"],value["n"]),([4,0.8],2,4))
        self.assertEqual(value["pts"],[[1,0.5],[2,-0.1],[4,0.8]])
        self.assertIsNone(frame_summary("t",[None],[],None)["max"])


class SeismicMonitorFramesTests(unittest.TestCase):
    def test_frames(self):
        if not _monitor_code(self, "frames"):
            return
        from seismic.monitor import frames as m
        from collections import deque
        from unittest.mock import patch
        hist=deque(maxlen=12)
        with patch.dict(m.SHAKE,{},clear=True),patch.object(m,"points",return_value=[1]),patch.object(m,"picture",return_value=b"GIF-test") as image,patch.object(m,"read_image",return_value=[0.5]),patch.object(m,"HIST",hist),patch.object(m,"detect",return_value=(None,[])) as detect:
            frame=m.shake_at("20250101000001")
            self.assertIs(m.shake_at("20250101000001"),frame)
            image.assert_called_once()
            m.shake_at("20250101000000")
            self.assertEqual(len(hist),1)
            detect.assert_called_once()
            m.shake_at("20250101000003")
            self.assertEqual(len(hist),2)
            m.shake_at("20250101000007")
            self.assertEqual(list(hist),[("20250101000007",[0.5])])


class SeismicMonitorIntensityTests(unittest.TestCase):
    def test_intensity(self):
        if not _monitor_code(self, "intensity"):
            return
        from seismic.monitor.intensity import rt_class
        values=[0.49,0.5,1.5,2.5,3.5,4.5,5,5.5,6,6.5]
        self.assertEqual(list(map(rt_class,values)),["0","1","2","3","4","5약","5강","6약","6강","7"])


class SeismicMonitorRingTests(unittest.TestCase):
    def test_ring(self):
        if not _monitor_code(self, "ring"):
            return
        from seismic.monitor.ring import ring
        points=ring(135,30,111.32)
        self.assertEqual(len(points),73)
        self.assertEqual(points[0],points[-1])
        self.assertEqual((points[0],points[36]),([135,31],[135,29]))
        self.assertEqual(len(ring(139,35,6,24)),25)


class SeismicMonitorVelocityTests(unittest.TestCase):
    def test_velocity(self):
        if not _monitor_code(self, "velocity"):
            return
        from seismic.monitor.velocity import VP,VS
        self.assertEqual((VP,VS),(6.0,3.5))
