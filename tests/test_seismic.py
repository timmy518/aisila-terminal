import unittest


class SeismicReportsTests(unittest.TestCase):
    def test_reports(self):
        from seismic import reports as m
        from unittest.mock import patch
        import jp_quake,main
        self.assertIs(jp_quake.layer_jma,m.layer_jma)
        self.assertIs(jp_quake.LAYERS["jp_jma"],m.layer_jma)
        if len(main.app.routes)==81:
            self.assertEqual(set(jp_quake.LAYERS),{"jp_jma"})
            self.assertFalse(jp_quake.router.routes)
            self.assertFalse(hasattr(jp_quake,"eew_at"))
        else:
            self.assertEqual(set(jp_quake.LAYERS),{"jp_jma","jp_shake","jp_eew"})
            self.assertEqual(len(jp_quake.router.routes),5)
            self.assertTrue(callable(jp_quake.eew_at))
        sample=dict(eid="sample",at="2025-01-01T00:00:00Z",rdt="2025-01-01T00:05:00Z",cod="+32.4+130.6-10000/",maxi="5-",mag="6.0")
        with patch.dict(m.JMA,at=0,rows=None,error=""),patch.object(m.requests,"get") as get,patch.object(m.time,"time",return_value=1735690000):
            get.return_value.json.return_value=[sample]
            data=m.layer_jma({})
            row,=data["rows"]
            self.assertEqual(row[:3],[130.6,32.4,6])
            self.assertEqual(row[5:8],[10,"5-","5약"])
            self.assertEqual(m.layer_jma({})["rows"],[row])
            self.assertEqual(get.call_count,1)


class SeismicLabelsTests(unittest.TestCase):
    def test_labels(self):
        from seismic.labels import PREF_KO,SHINDO_KO
        self.assertEqual(len(PREF_KO),48)
        self.assertEqual(PREF_KO[13],"도쿄")
        self.assertEqual(PREF_KO[47],"오키나와")
        self.assertEqual([SHINDO_KO[k] for k in ("5-","5+","6-","6+")],["5약","5강","6약","6강"])


class SeismicHypocenterTests(unittest.TestCase):
    def test_hypocenter(self):
        from seismic.hypocenter import where
        self.assertEqual(where("+32.4+130.6-10000/"),(32.4,130.6,10))
        self.assertEqual(where("-33.5-174.25/"),(-33.5,-174.25,None))
        self.assertIsNone(where(None))


class SeismicCombineTests(unittest.TestCase):
    def test_combine(self):
        from seismic.combine import merge_bulletins
        sample={"eid":"1","rdt":"a","at":"time","cod":"+34+131-5000/","anm":"sample"}
        later={"eid":"1","rdt":"b","maxi":"5-","ttl":"test"}
        skipped={"eid":"2","rdt":"c","ift":"取消"}
        data=merge_bulletins([later,sample,skipped])
        self.assertEqual(set(data),{"1"})
        self.assertEqual(data["1"]["lat"],34)
        self.assertEqual(data["1"]["depth"],5)
        self.assertEqual(data["1"]["maxi"],"5-")
        self.assertEqual(data["1"]["ttl"],"test")


class SeismicRowsTests(unittest.TestCase):
    def test_rows(self):
        from seismic import rows as m
        from unittest.mock import patch
        sample=dict(lat=35,lon=139,depth=10,at="2025-01-01T00:00:00Z",int=[{"code":"1","maxi":"2"},{"code":"13","maxi":"5+"}])
        data={"a":sample,"b":dict(sample,at="2024-01-01T00:00:00Z"),"c":dict(sample,at="bad"),"d":{}}
        with patch.object(m.time,"time",return_value=1735690000):
            row,=m.report_rows(data)
            self.assertEqual(row[8],"도쿄 5강 · 홋카이도 2")
            self.assertEqual(row[5],10)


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


class SeismicAlertsImpactTests(unittest.TestCase):
    def test_impact(self):
        from seismic.alerts import impact as m
        from unittest.mock import patch
        rows=[[139,35,"sample",5.1,"1",kind,"test",100] for kind in ("국내","국외")]
        with patch.object(m,"kma_quakes",return_value=(rows,"sample")):
            self.assertEqual(m.kr_impact(),dict(error="sample",rows=[dict(lon=139,lat=35,name="sample",mag=5.1,int="1",rem="test",ts=100)]))


class SeismicAlertsDistanceTests(unittest.TestCase):
    def test_distance(self):
        from seismic.alerts.distance import km
        self.assertEqual(km((37,129),(37,129)),0)
        self.assertAlmostEqual(km((0,0),(0,1)),111.194927,places=5)
        self.assertAlmostEqual(km((0,179.5),(0,-179.5)),111.194927,places=5)


class SeismicAlertsMatchesTests(unittest.TestCase):
    def test_matches(self):
        from seismic.alerts.matches import pair
        j=[130,35,4,"sample",200]
        k=[130,35,"k",4,"","국내","",380]
        f=[131]+k[1:]
        self.assertEqual(pair(j,[f,k]),(0.0,k))
        self.assertIsNone(pair(j,[k[:7]+[None],k[:7]+[381],[135]+k[1:]]))


class SeismicAlertsAreaTests(unittest.TestCase):
    def test_area(self):
        from seismic.alerts.area import KR_BOX,KR_WEST
        self.assertEqual(KR_BOX,(123,32,132.5,40.5))
        self.assertEqual(KR_WEST,130.2)


class SeismicAlertsMarkersTests(unittest.TestCase):
    def test_markers(self):
        from seismic.alerts.markers import comparison_features
        row=[130,35,4,"j",200,10,"5-","5약","area","title","en"]
        k=[130.1,35,"k",4.2,"2","국내","",200]
        self.assertEqual(comparison_features([[137]+row[1:],[131]+row[1:]],[]),[])
        one,=comparison_features([row],[])
        self.assertEqual(one["geometry"]["coordinates"],[130,35])
        a,b=comparison_features([row],[k])
        self.assertEqual(a["properties"]["kname"],"k")
        self.assertEqual(b["geometry"],{"type":"LineString","coordinates":[[130.1,35],[130,35]]})


class SeismicAlertsKoreanMapTests(unittest.TestCase):
    def test_korean_map(self):
        from seismic.alerts import korean_map as m
        from unittest.mock import patch
        with patch.object(m.jp_quake,"layer_jma",side_effect=ValueError()),patch.object(m,"kma_quakes",return_value=([],"sample")):
            self.assertEqual(m.layer_kr_jma({}),dict(type="FeatureCollection",features=[],every=60,note="sample"))


class SeismicAlertsForeignTests(unittest.TestCase):
    def test_foreign(self):
        from seismic.alerts.foreign import attach_impact
        row=[139,35,5,"sample",500]
        body={"cols":["sample"],"rows":[row]}
        k=[139,35,"k",5.2,"진도 2","국외","test",800]
        other=k[:3]+[5.3,"1","국외","",499]
        cols,rows=attach_impact(body,[k,other])
        self.assertEqual(cols,["sample","kr"])
        self.assertEqual(rows[0][-1],"규모 5.3 · 국내 진도 1")
        self.assertEqual(attach_impact(body,[k])[1][0][-1],"규모 5.2 · 국내 진도 2 · test")
        self.assertEqual(attach_impact(body,[k[:7]+[801],[131]+k[1:],k[:5]+["국내"]+k[6:]])[1][0][-1],"")
        self.assertEqual(body["cols"],["sample"])
        self.assertEqual(len(row),5)


class SeismicAlertsJapanMapTests(unittest.TestCase):
    def test_japan_map(self):
        from seismic.alerts import japan_map as m
        from unittest.mock import patch
        import quake_alerts
        self.assertIs(quake_alerts.LAYERS["jp_jma"],m.layer_jp_jma_kr)
        self.assertEqual(set(quake_alerts.LAYERS),{"jp_jma","kr_quake_jma"})
        self.assertEqual([r.path for r in quake_alerts.router.routes],["/quake/alerts","/quake/kr_impact"])
        row=[139,35,5,"sample",500]
        body={"cols":["test"],"rows":[row],"every":60}
        with patch.object(m.jp_quake,"layer_jma",return_value=body),patch.object(m,"kma_quakes",side_effect=ValueError()):
            self.assertEqual(m.layer_jp_jma_kr({}),{"cols":["test","kr"],"rows":[row+[""]],"every":60})
