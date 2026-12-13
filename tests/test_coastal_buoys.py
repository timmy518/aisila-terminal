import unittest


class CoastalBuoysStationsTests(unittest.TestCase):
    def test_stations(self):
        from coastal.buoys.stations import DART,STALE_H
        self.assertEqual(len(DART),12)
        self.assertEqual(STALE_H,6)
        for code,(lat,lon,name) in DART.items():
            self.assertTrue(code.isdigit() and name)
            self.assertTrue(-180<=lon<=180 and -90<=lat<=90)


class CoastalBuoysReadTests(unittest.TestCase):
    def test_read(self):
        from coastal.buoys import read as m
        from unittest.mock import patch
        with patch.object(m,"HTTP") as client:
            response=client.get.return_value
            response.status_code=206
            response.text="# rows\n1970 01 01 00 01 00 1 100.0\n1970 01 01 00 00 00 3 101\nbad row"
            self.assertEqual(m.dart_one("sample"),[(0,3,101.0),(60,1,100.0)])
            self.assertEqual(client.get.call_args.kwargs["headers"]["Range"],"bytes=0-8191")
            response.status_code=404
            with self.assertRaisesRegex(RuntimeError,"HTTP 404"):
                m.dart_one("sample")


class CoastalBuoysDeviationTests(unittest.TestCase):
    def test_deviation(self):
        from coastal.buoys.deviation import deviation
        rows=[(t*600,1,100+t) for t in range(10)]
        self.assertEqual(deviation(rows,6000,110.3),30.0)
        self.assertIsNone(deviation(rows[:5],6000,110))
        self.assertIsNone(deviation([(600,1,100)]*10,6000,110))


class CoastalBuoysEventsTests(unittest.TestCase):
    def test_events(self):
        from coastal.buoys.events import dart_eval
        self.assertIsNone(dart_eval([]))
        self.assertEqual(dart_eval([(0,2,99),(14400,1,99)]),(14400,"event",99,None,0))
        self.assertEqual(dart_eval([(0,3,99),(14401,1,99)]),(14401,"normal",99,None,None))


class CoastalBuoysStationTests(unittest.TestCase):
    def test_station(self):
        from coastal.buoys import station as m
        from unittest.mock import patch
        with patch.object(m.time,"time",return_value=50000),patch.object(m,"dart_one",side_effect=[[(50000,1,20)],[(0,1,20)],RuntimeError("HTTP 404")]):
            a,b,c=[m.station("sample",35,140,"test") for _ in range(3)]
            self.assertEqual([r["mode"] for r in (a,b,c)],["normal","stale","stale"])
            self.assertIsNone(b["dev"])
            self.assertEqual(c["error"],"HTTP 404")


class CoastalBuoysSnapshotTests(unittest.TestCase):
    def test_snapshot(self):
        from coastal.buoys import snapshot as m
        from unittest.mock import patch
        with patch.object(m,"DART_CACHE",{"at":0,"rows":None}),patch.object(m,"DART",{"1":(32,140,"sample")}), \
             patch.object(m.time,"time",return_value=1000) as clock,patch.object(m.time,"sleep"), \
             patch.object(m,"station",side_effect=[{"mode":"event"},{"mode":"normal"}]) as station:
            first=m.dart_state()
            clock.return_value=1059
            self.assertIs(m.dart_state(),first)
            clock.return_value=1060
            second=m.dart_state()
            clock.return_value=1359
            self.assertIs(m.dart_state(),second)
            self.assertEqual(station.call_count,2)


class CoastalBuoysLayerTests(unittest.TestCase):
    def test_layer(self):
        from coastal.buoys import layer as m
        from unittest.mock import patch
        sample=dict(lon=140,lat=34,mode="event",id="1",name="sample",error="",h=100,dev=1,ts=500,since=300)
        with patch.object(m,"dart_state",return_value=[sample]):
            data=m.layer_dart({})
            row,=data["rows"]
            self.assertEqual(len(row),len(data["cols"]))
            self.assertEqual(row[2],"감지")
            self.assertEqual(row[-3:],[1,500,300])
