import unittest


class CoastalPathsTests(unittest.TestCase):
    def test_paths(self):
        from coastal import paths as m
        from secret_vault import data_dir
        from pathlib import Path
        from app_paths import BASE
        self.assertEqual(Path(m.SETTINGS_FILE),Path(data_dir())/"settings.json")
        self.assertEqual(Path(m.BASE_FILE),Path(BASE)/"atlas_data"/"kr_tide"/"baseline.json")


class CoastalPolicyTests(unittest.TestCase):
    def test_policy(self):
        from coastal import policy as m
        import ioc_tide,kr_tide
        self.assertEqual((m.FACTOR,m.RUN_MIN,m.EVERY_S),(1.5,3,300))
        self.assertEqual(ioc_tide.FACTOR,kr_tide.FACTOR)
        self.assertEqual(ioc_tide.RUN_MIN,kr_tide.RUN_MIN)


class CoastalSmoothingTests(unittest.TestCase):
    def test_smoothing(self):
        from coastal.smoothing import med3
        for values in ([],[1],[1,2]):
            self.assertEqual(med3(values),values)
            self.assertIsNot(med3(values),values)
        example=[1,2,100,3,4]
        self.assertEqual(med3(example),[1,2,3,4,4])
        self.assertEqual(example[2],100)


class CoastalQuadraticTests(unittest.TestCase):
    def test_quadratic(self):
        from coastal.quadratic import quad_pred
        xs=list(range(-105,-14))
        future=list(range(-14,1))
        for fn in (lambda x:3,lambda x:4*x+2,lambda x:2*x*x+5*x+3):
            predicted=quad_pred(xs,[fn(x) for x in xs],future)
            self.assertEqual(len(predicted),len(future))
            for x,value in zip(future,predicted):
                self.assertAlmostEqual(value,fn(x),places=6)


class CoastalResidualsTests(unittest.TestCase):
    def test_residuals(self):
        from coastal.residuals import residual
        self.assertIsNone(residual([1]*105))
        values=[x*x-2*x+3 for x in range(106)]
        values[-1]+=8.5
        output=residual(values)
        self.assertEqual(len(output),15)
        for value in output[:-1]:
            self.assertAlmostEqual(value,0,places=6)
        self.assertAlmostEqual(output[-1],8.5,places=6)


class CoastalDescriptionTests(unittest.TestCase):
    def test_description(self):
        from coastal.description import how
        sample=dict(state="normal",basis="a",wx="b",error="c")
        self.assertEqual(how(sample,{"normal":"sample"}),"sample · 근거: a · 특보: b · c")
        self.assertEqual(how({"state":"normal"}),"평소")


class CoastalCommonInputsTests(unittest.TestCase):
    def test_common_inputs(self):
        import ioc_tide,kr_tide
        from coastal import policy
        self.assertEqual(ioc_tide.SETTINGS_FILE,kr_tide.SETTINGS_FILE)
        self.assertEqual(ioc_tide.FACTOR,policy.FACTOR)
        self.assertEqual(ioc_tide.RUN_MIN,policy.RUN_MIN)
        values=list(range(160))
        self.assertEqual(ioc_tide.residual(values),kr_tide.residual(kr_tide.med3(values[-106:])))
        values[-1]=None
        self.assertIsNone(ioc_tide.residual(values))


class CoastalErrorsTests(unittest.TestCase):
    def test_errors(self):
        from coastal.failures import TideError,problem
        from secrets import token_hex
        from urllib.parse import quote
        value=token_hex(16)+"/"+token_hex(6)
        for error in (RuntimeError(value),ValueError(quote(value,safe="")),OSError(value)):
            message=problem(error)
            self.assertFalse(value in message or quote(value,safe="") in message)
            self.assertIn(type(error).__name__,message)
        self.assertEqual(problem(TideError("HTTP 404")),"HTTP 404")


class CoastalCalibrationTests(unittest.TestCase):
    def test_calibration(self):
        from coastal.calibration import calibrate
        def sample(values):
            return [-len(values),1]
        self.assertIsNone(calibrate([1]*505,sample))
        self.assertEqual(calibrate([1]*506,sample),504)
        self.assertEqual(calibrate([1]*506,lambda _: [0]),0)
        self.assertIsNone(calibrate([1]*506,lambda _: None))


class CoastalDurationTests(unittest.TestCase):
    def test_duration(self):
        from coastal.duration import trailing_minutes
        self.assertEqual(trailing_minutes([],3),0)
        self.assertEqual(trailing_minutes([5,5,3],3),0)
        self.assertEqual(trailing_minutes([4,2,4,-5,6],3),3)
        self.assertEqual(trailing_minutes([4,float("nan"),5],3),1)


class CoastalCandidatesTests(unittest.TestCase):
    def test_candidates(self):
        from coastal.candidates import candidates
        over,other,show={"state":"over"},{"state":"anom"},{"state":"show"}
        self.assertEqual(candidates([over,other,show],False),[])
        self.assertEqual(candidates([over,other,show],True),[over,other])
        self.assertEqual(len(candidates([over,over],False)),2)
        self.assertEqual(candidates([show],True),[])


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
