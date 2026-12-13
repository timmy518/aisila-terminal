import unittest


class WeatherKrPathsTests(unittest.TestCase):
    def test_paths(self):
        from weather_kr import paths as m
        from app_paths import BASE
        from pathlib import Path
        from secret_vault import data_dir
        self.assertEqual({Path(m.SETTINGS_FILE).parent,Path(m.USAGE_FILE).parent},{Path(data_dir())})
        self.assertEqual(Path(m.STN_FILE).parent,Path(BASE)/"atlas_data")
        self.assertEqual(Path(m.CATALOG_FILE).parent,Path(BASE))
        self.assertTrue(Path(m.CATALOG_FILE).is_file())


class WeatherKrErrorsTests(unittest.TestCase):
    def test_errors(self):
        from weather_kr.errors import KmaError
        import kma
        self.assertIs(kma.KmaError,KmaError)
        self.assertIsInstance(KmaError("test"),RuntimeError)


class WeatherKrFallbackTests(unittest.TestCase):
    def test_fallback(self):
        from weather_kr import fallback as m
        from unittest.mock import patch, Mock
        with patch.object(m,"_MEM",{}),patch.object(m.secret_vault,"is_secret_key",return_value=True), \
             patch.object(m.secret_vault,"get_secret",return_value="example") as lookup:
            self.assertEqual(m._conf("example"),"example")
            lookup.assert_called_once_with("example")
            make=Mock(side_effect=[42,OSError(),OSError()])
            self.assertEqual(m._cached("sample",10,make),42)
            self.assertEqual(m._cached("sample",10,make),42)
            m._MEM["sample"]=(0,42)
            self.assertEqual(m._cached("sample",10,make),42)
            with self.assertRaises(OSError):
                m._cached("new",10,make)


class WeatherKrHooksTests(unittest.TestCase):
    def test_hooks(self):
        from weather_kr import hooks as m
        import kma
        from unittest.mock import patch
        with patch.dict(m.HOOK):
            kma.attach(conf=str.upper)
            self.assertEqual(kma.conf("test"),"TEST")
            m.attach(cached=lambda key,ttl,make:(key,ttl,make()))
            self.assertEqual(m.cached("sample",42,lambda:5),("sample",42,5))
            self.assertEqual(kma.conf("test"),"TEST")


class WeatherKrClockTests(unittest.TestCase):
    def test_clock(self):
        from weather_kr import clock as c
        from datetime import timezone
        self.assertEqual(c.epoch("197001010900"),0)
        self.assertEqual(c.epoch("197001010900",timezone.utc),32400)
        self.assertEqual(c.epoch("202302290900"),0)
        self.assertEqual(c.kst_now(7,10).minute%10,0)
        self.assertEqual(c.utc_now(0,60).minute,0)
        self.assertEqual(len(c.ymd(c.kst_now())),12)
        self.assertRegex(c.today(),r"^\d{4}-\d{2}-\d{2}$")


class WeatherKrLayersTests(unittest.TestCase):
    def test_layers(self):
        from weather_kr import layers as m
        from unittest.mock import patch,Mock
        maker=Mock(side_effect=m.KmaError("temporary"))
        live=m.layer("sample",90,maker,["x"])
        with patch.object(m,"BAD",{}),patch.object(m,"conf",side_effect=["",True,True]), \
             patch.object(m,"cached",side_effect=lambda name,ttl,make:make()):
            self.assertEqual(live({})["need"],"kma_key")
            maker.assert_not_called()
            for _ in range(2):
                with self.assertRaises(m.KmaError):
                    live({})
            maker.assert_called_once()


class WeatherKrTsunamiMapBoundsTests(unittest.TestCase):
    def test_map_bounds(self):
        from weather_kr.tsunami import map_bounds as m
        for lo,hi in ((0,2),(1,3)):
            self.assertLessEqual(m.TSU_BOX[lo],m.TSU_COAST[lo])
            self.assertLess(m.TSU_COAST[lo],m.TSU_COAST[hi])
            self.assertLessEqual(m.TSU_COAST[hi],m.TSU_BOX[hi])


class WeatherKrTsunamiCurrentTests(unittest.TestCase):
    def test_current(self):
        from weather_kr.tsunami import current as m
        from unittest.mock import patch
        first={"issued":800,"warn":"강원"}
        second={"issued":1000,"msg":"관측 정보"}
        with patch.dict(m.TSU,hold=first,recs=[second]):
            self.assertEqual(m.current("",1050),(first,second,True,3))
            self.assertEqual(m.current("kma_key",1050),(None,None,False,-1))


class WeatherKrTsunamiMatchingTests(unittest.TestCase):
    def test_matching(self):
        from weather_kr.tsunami import matching as m
        from unittest.mock import patch
        record={"warn":"부산광역시","issued":1000}
        with patch.dict(m.TSU,msgs=[{"tm":1100},{"tm":980},{"tm":0}]):
            areas,msg=m.match_bulletin(record,True)
            self.assertEqual(areas[0]["zone"],"부산")
            self.assertEqual(msg["tm"],980)
            self.assertEqual(m.match_bulletin(record,False),([],None))
            m.TSU["msgs"]=[{"tm":1181}]
            self.assertIsNone(m.match_bulletin(record,True)[1])


class WeatherKrTsunamiPointsTests(unittest.TestCase):
    def test_points(self):
        from weather_kr.tsunami.points import display_points
        areas=[{"lvl":0,"lon":126,"lat":35},{"lvl":2,"lon":128,"lat":37}]
        self.assertEqual(display_points(areas,{},True,2),([(128,37)],False))
        pts,coast=display_points([],{"lon":0,"lat":0},True,2)
        self.assertTrue(coast)
        self.assertEqual(len(pts),2)
        self.assertEqual(display_points([],None,False,-1),([],False))


class WeatherKrTsunamiViewTests(unittest.TestCase):
    def test_view(self):
        from weather_kr.tsunami import view as m
        from unittest.mock import patch
        first={"issued":800,"warn":"부산"}
        second={"issued":1000,"msg":"관측 정보"}
        with patch.dict(m.TSU,hold=first,recs=[second],msgs=[{"tm":805}],error=""),patch.object(m.time,"time",return_value=1050):
            view=m.tsu_view()
            self.assertTrue(view["current"])
            self.assertEqual(view["level"],3)
            self.assertEqual(view["later"]["issued"],1000)
            self.assertEqual(view["msg"]["tm"],805)
            self.assertEqual(len(view["bbox"]),4)
            self.assertIsNone(m.tsu_view(need="kma_key")["rec"])


class WeatherKrTsunamiServiceTests(unittest.TestCase):
    def test_service(self):
        from weather_kr.tsunami import service as m
        import kma
        from unittest.mock import patch
        with patch.dict(m.TSU,busy=False,at=0),patch.object(m,"conf",side_effect=["",True,True]), \
             patch.object(m.threading,"Thread") as worker,patch.object(m.time,"time",return_value=500):
            self.assertEqual(kma.tsunami_state()["need"],"kma_key")
            worker.assert_not_called()
            m.tsunami_state()
            m.tsunami_state()
            worker.assert_called_once()
            worker.return_value.start.assert_called_once()


class WeatherKrTsunamiLayerTests(unittest.TestCase):
    def test_layer(self):
        from weather_kr.tsunami import layer as m
        from weather_kr.tsunami.view import tsu_view
        from weather_kr.tsunami.state import TSU
        from unittest.mock import patch
        with patch.dict(TSU,hold=None,recs=[{"issued":800,"adv":"부산"}],msgs=[],error=""),patch("time.time",return_value=850), \
             patch.object(m,"tsunami_state",side_effect=[tsu_view(),tsu_view("kma_key")]):
            table=m.live_tsunami({})
            row,=table["rows"]
            self.assertEqual(len(row),len(m.TSU_COLS))
            self.assertIn("부산",row[2])
            self.assertEqual(m.live_tsunami({})["rows"],[])


class WeatherKrTsunamiRoutesTests(unittest.TestCase):
    def test_routes(self):
        from weather_kr.tsunami import routes as m
        from unittest.mock import patch
        sample={"current":False,"areas":[]}
        with patch.object(m,"tsunami_state",return_value=sample):
            self.assertIs(m.get_tsunami(),sample)


class WeatherKrRegistryTests(unittest.TestCase):
    def test_registry(self):
        from weather_kr.registry import LIVE
        from weather_kr.tsunami.layer import live_tsunami
        import kma
        self.assertIs(kma.LIVE,LIVE)
        self.assertEqual(len(LIVE),21)
        self.assertTrue(all(name.startswith("kma_") and callable(handler) for name,handler in LIVE.items()))
        self.assertIs(LIVE["kma_tsunami"],live_tsunami)


class WeatherKrRegistrationTests(unittest.TestCase):
    def test_registration(self):
        import kma
        from weather_kr import hooks,hub,usage
        from weather_kr.tsunami.service import tsunami_state
        self.assertIs(kma.conf,hooks.conf)
        self.assertIs(kma.attach,hooks.attach)
        self.assertIs(kma.hub_text,hub.hub_text)
        self.assertIs(kma.usage,usage.usage)
        self.assertIs(kma.tsunami_state,tsunami_state)
        self.assertEqual([r.path for r in kma.router.routes],[
            "/kma/usage","/kma/catalog","/kma/item/{item_id}","/kma/call/{item_id}","/kma/tsunami",
        ])
