import unittest


class SeismicAlertsCriteriaTests(unittest.TestCase):
    def test_criteria(self):
        from seismic.alerts import criteria as m
        self.assertEqual((m.KR_LAND,m.KR_SEA,m.RECENT_S),(3.5,4.0,1800))
        self.assertFalse(m.RE_SEA.search("산악 지역"))
        self.assertTrue(m.RE_SEA.search("인근 해역"))
        self.assertEqual(m.JP_SHINDO,("5-","5+","6-","6+","7"))


class SeismicAlertsRulesTests(unittest.TestCase):
    def test_rules(self):
        import main
        from monitoring.quake_cache import C
        from seismic.alerts.rules import RULES
        self.assertEqual(len(RULES),6)
        self.assertIn("3.5",RULES[0])
        self.assertIn("4.0",RULES[0])
        self.assertIn("관측 최대 진도",RULES[2])
        private=len(main.app.routes)==86
        self.assertEqual("예상 최대 진도" in RULES[2],private)
        self.assertEqual("eew" in C,private)


class SeismicAlertsKoreanTsunamiTests(unittest.TestCase):
    def test_korean_tsunami(self):
        from seismic.alerts import korean_tsunami as m
        from unittest.mock import patch
        sample=dict(level=1,current=True,issued=100,rec={"adv":"sample","mag":4.5},msg=dict(ann="a"*168),center=[130,36])
        with patch.object(m.kma,"tsunami_state",return_value=sample) as get:
            item,=m.kr_tsunami_items(1900)
            self.assertEqual((item["level"],item["lon"],item["lat"],item["ts"]),(2,130,36,100))
            self.assertIn("a"*160+"…",item["body"])
            self.assertEqual(m.kr_tsunami_items(1901),[])
            get.return_value=dict(sample,level=3)
            self.assertEqual(m.kr_tsunami_items(3000)[0]["level"],4)
            self.assertEqual(m.kr_tsunami_items(3000)[0]["ts"],3000)
            get.return_value=dict(sample,level=2,current=False)
            self.assertEqual(m.kr_tsunami_items(3000),[])


class SeismicAlertsKoreanQuakesTests(unittest.TestCase):
    def test_korean_quakes(self):
        from seismic.alerts import korean_quakes as m
        from unittest.mock import patch
        a=[128,36,"지역",3.5,"","국내","",100]
        rows=[a,a[:3]+[3.49]+a[4:],a[:2]+["해역"]+a[3:],a[:2]+["해역",4.0]+a[4:],
              a[:4]+["","국외"]+a[6:],a[:4]+["진도 2","국외"]+a[6:],a[:7]+[None]]
        with patch.object(m,"kma_quakes",return_value=(rows,"")):
            items=m.kr_items(1900)
            self.assertEqual([i["kind"] for i in items],["kr","kr","kr_foreign"])
            self.assertIn("바다",items[1]["title"])
            self.assertIn("진도 2",items[2]["body"])
            self.assertEqual(m.kr_items(1901),[])


class SeismicAlertsJmaQuakesTests(unittest.TestCase):
    def test_jma_quakes(self):
        from seismic.alerts import jma_quakes as m
        from unittest.mock import patch
        a=[137,35,5,"sample",100,8,"5-","5약","area","",""]
        rows=[a,a[:4]+[99]+a[5:],a[:6]+["4"]+a[7:]]
        out=[]
        with patch.object(m.jp_quake,"layer_jma",return_value={"rows":rows}) as get:
            m.append_quakes(out,1900)
            self.assertEqual(len(out),1)
            self.assertEqual((out[0]["kind"],out[0]["id"]),("jp_quake","jpq:100:sample"))
            get.side_effect=ValueError()
            m.append_quakes(out,1900)
            self.assertEqual(len(out),1)


class SeismicAlertsJmaTsunamiTests(unittest.TestCase):
    def test_jma_tsunami(self):
        from seismic.alerts import jma_tsunami as m
        from unittest.mock import patch
        a={"lvl":3,"name":"a","height":"test","kind":"sample","code":next(iter(m.jp_tsunami.EAST_SEA))}
        data=dict(areas=[a],level=3,bbox=[130,30,140,40],key="test")
        out=[]
        with patch.object(m.jp_tsunami,"tsunami_state",return_value=data) as state:
            m.append_tsunami(out,100)
            self.assertEqual((out[0]["region"],out[0]["level"],out[0]["lon"],out[0]["lat"]),("kr",4,135,35))
            state.return_value=dict(data,areas=[dict(a,code="example",lvl=2)],level=2)
            m.append_tsunami(out,100)
            self.assertEqual((out[1]["region"],out[1]["level"]),("jp",3))
            state.side_effect=ValueError()
            m.append_tsunami(out,100)
            self.assertEqual(len(out),2)


class SeismicAlertsJapanTests(unittest.TestCase):
    def test_japan(self):
        import main
        from seismic.alerts import japan as m
        from unittest.mock import patch
        private=len(main.app.routes)==86
        self.assertEqual(hasattr(m,"append_early"),private)
        def add(tag):
            return lambda out,now:out.append(tag)
        with patch.object(m,"append_early",create=True,side_effect=add("first")),patch.object(m,"append_quakes",side_effect=add("observed")),patch.object(m,"append_tsunami",side_effect=add("coast")):
            self.assertEqual(m.jp_items(1),(["first"] if private else [])+["observed","coast"])


class SeismicAlertsKoreanTideTests(unittest.TestCase):
    def test_korean_tide(self):
        from seismic.alerts import korean_tide as m
        from unittest.mock import patch
        records=[dict(name="a",lat=35+n,lon=128+n,res=8.0,basis="sample") for n in range(3)]
        with patch.object(m.tsunami_gate,"official",side_effect=ValueError()),patch.object(m.kr_tide,"suspect",return_value=records) as get:
            row,=m.tide_items(1000)
            get.assert_called_once_with(False)
            self.assertEqual((row["lat"],row["lon"],row["region"]),(36,129,"kr"))
            self.assertTrue(row["id"].endswith(":3+"))
            get.return_value=[]
            self.assertEqual(m.tide_items(1000),[])


class SeismicAlertsIocTideTests(unittest.TestCase):
    def test_ioc_tide(self):
        from seismic.alerts import ioc_tide as m
        from unittest.mock import patch
        a=dict(name="a",country="한국",lat=35,lon=129,res=20,basis="test")
        with patch.object(m.tsunami_gate,"official",return_value="sample"),patch.object(m.ioc_tide,"suspect",return_value=[a]) as get:
            self.assertEqual(m.ioc_items(1000)[0]["region"],"kr")
            get.assert_called_once_with(True)
            get.return_value=[a]+[dict(a,country="일본")]*7
            row,=m.ioc_items(1000)
            self.assertEqual(row["region"],"jp")
            self.assertIn("…",row["body"])
            self.assertEqual(row["body"].count("일본 a"),5)


class SeismicAlertsFeedTests(unittest.TestCase):
    def test_feed(self):
        from seismic.alerts import feed as m
        from unittest.mock import patch
        from contextlib import ExitStack
        with ExitStack() as stack:
            stack.enter_context(patch.object(m.time,"time",return_value=123.9))
            calls=[]
            for n,name in enumerate(("kr_tsunami_items","kr_items","jp_items","tide_items","ioc_items")):
                calls.append(stack.enter_context(patch.object(m,name,return_value=[{"ts":n}])))
            calls[1].side_effect=ValueError()
            body=m.alerts()
            self.assertEqual(body["now"],123)
            self.assertEqual([i["ts"] for i in body["items"]],[4,3,2,0])
            self.assertEqual(body["rules"],m.RULES)
            for call in calls:
                call.assert_called_once_with(123.9)
