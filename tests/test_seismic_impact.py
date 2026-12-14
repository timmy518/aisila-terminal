import unittest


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
