import unittest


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
