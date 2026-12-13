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
