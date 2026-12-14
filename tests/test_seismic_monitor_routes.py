import unittest

from monitor_fixture import _monitor_code


class SeismicMonitorCurrentRouteTests(unittest.TestCase):
    def test_current_route(self):
        if not _monitor_code(self, "current_route"):
            return
        from seismic.monitor import current_route as m
        from unittest.mock import patch
        from fastapi import HTTPException
        with patch.object(m,"now_t",return_value="20250301000000"),patch.object(m,"eew_at",return_value=None) as report,patch.object(m,"shake_at",side_effect=[None,{"n":1}]) as frame:
            self.assertNotIn("shake",m.quake_now())
            frame.assert_not_called()
            self.assertEqual(m.quake_now(1)["shake"],{"n":1})
            self.assertEqual([call.args[0] for call in frame.call_args_list],["20250301000000","20250228235959"])
            report.side_effect=ValueError()
            with self.assertRaises(HTTPException) as exc:
                m.quake_now()
            self.assertEqual(exc.exception.status_code,502)


class SeismicMonitorPointsRouteTests(unittest.TestCase):
    def test_points_route(self):
        if not _monitor_code(self, "points_route"):
            return
        from seismic.monitor import points_route as m
        from unittest.mock import patch
        from fastapi import HTTPException
        with patch.dict(m.PTS,about="sample",error=""),patch.object(m,"points",return_value=[list(range(8))]) as points:
            self.assertEqual(m.quake_points(),{"source":"sample","points":[list(range(6))]})
            points.return_value=None
            with self.assertRaises(HTTPException) as exc:
                m.quake_points()
            self.assertEqual(exc.exception.status_code,503)


class SeismicMonitorImageRouteTests(unittest.TestCase):
    def test_image_route(self):
        if not _monitor_code(self, "image_route"):
            return
        from seismic.monitor import image_route as m
        from fastapi import HTTPException
        from unittest.mock import patch
        t="20250101000000"
        with patch.object(m.time,"time",return_value=m.parse(t).timestamp()) as clock,patch.object(m,"picture",return_value=b"GIF-test") as pic:
            for kind,stamp in [("bad",t),("rt","a"),("rt","20250230000000")]:
                with self.assertRaises(HTTPException):
                    m.quake_img(kind,stamp)
            for offset in (-120,1800):
                clock.return_value=m.parse(t).timestamp()+offset
                with self.assertRaises(HTTPException) as exc:
                    m.quake_img("rt",t)
                self.assertEqual(exc.exception.status_code,404)
            pic.assert_not_called()
            clock.return_value-=1
            res=m.quake_img("rt",t)
            self.assertEqual((res.body,res.media_type),(b"GIF-test","image/gif"))
            self.assertEqual(res.headers["cache-control"],"private, max-age=900")


class SeismicMonitorStaticRouteTests(unittest.TestCase):
    def test_static_route(self):
        if not _monitor_code(self, "static_route"):
            return
        from seismic.monitor import static_route as m
        from fastapi import HTTPException
        from unittest.mock import patch
        with patch.dict(m.KEEP,{},clear=True),patch.object(m,"get") as get:
            with self.assertRaises(HTTPException):
                m.quake_static("wrong")
            get.assert_not_called()
            get.return_value.status_code=200
            get.return_value.content=b"incorrect"
            with self.assertRaises(HTTPException) as exc:
                m.quake_static("base")
            self.assertEqual(exc.exception.status_code,502)
            get.return_value.content=b"GIF-test"
            self.assertEqual(m.quake_static("base").body,b"GIF-test")
            self.assertEqual(m.quake_static("base").headers["cache-control"],"private, max-age=86400")
            self.assertEqual(get.call_count,2)


class SeismicMonitorStatusTests(unittest.TestCase):
    def test_status(self):
        if not _monitor_code(self, "status"):
            return
        from seismic.monitor import status as m
        from unittest.mock import patch
        with patch.dict(m.CLOCK,at=10,offset=1.37),patch.dict(m.EVENT,cur=dict(id="a",last=3,n=2,level=4,top=[1])),patch.dict(m.SHAKE,{"1":None,"3":None},clear=True),patch.object(m.time,"time",return_value=18):
            out=m.status()
            self.assertEqual((out["synced"],out["synced_ago_s"],out["offset_s"],out["shake_last"]),(True,8,1.4,"3"))
            self.assertEqual(out["event"],dict(id="a",last=3,n=2,level=4))


class SeismicMonitorStatusRouteTests(unittest.TestCase):
    def test_status_route(self):
        if not _monitor_code(self, "status_route"):
            return
        import jp_quake
        from seismic.monitor import status_route as m
        from unittest.mock import patch
        self.assertEqual([r.path for r in jp_quake.router.routes],["/jp/quake/"+p for p in ["now","points","img/{kind}/{t}","static/{name}","status"]])
        with patch.object(m,"status",return_value={"synced":True}):
            self.assertEqual(m.get_status(),{"synced":True})


class SeismicMonitorStationsLayerTests(unittest.TestCase):
    def test_stations_layer(self):
        if not _monitor_code(self, "stations_layer"):
            return
        from seismic.monitor import stations_layer as m
        from unittest.mock import patch
        lst=[["a","A",13,"",35,139],["b","B",80,"",34,135]]
        with patch.dict(m.PTS,list=lst,error=""),patch.object(m,"now_t",return_value="20250101000000"),patch.object(m,"shake_at") as frame:
            frame.return_value={"pts":[[0,5],[1,1]],"rising":[0],"t":"20250101000000"}
            self.assertEqual(m.layer_shake({})["rows"],[[135,34,1,"1","B","","b",0],[139,35,5,"5강","A","도쿄","a",1]])
            frame.return_value=None
            self.assertEqual(m.layer_shake({})["rows"],[])
            frame.side_effect=RuntimeError("sample")
            self.assertEqual(m.layer_shake({})["every"],5)


class SeismicMonitorAttributesTests(unittest.TestCase):
    def test_attributes(self):
        if not _monitor_code(self, "attributes"):
            return
        from seismic.monitor.attributes import attributes
        params=attributes(dict(origin_time="20250101000000",calcintensity="6強",report_num="2",is_final="true",is_training="true",alertflg="警報"))
        self.assertEqual((params["num"],params["shindo"],params["alert"]),("제2보 · 최종","6강","경보 · 훈련"))


class SeismicMonitorFeaturesTests(unittest.TestCase):
    def test_features(self):
        if not _monitor_code(self, "features"):
            return
        from seismic.monitor.features import wave_features
        props={"name":"test"}
        for sec,expected in [(0,["epi"]),(2,["P","epi"]),(3,["S","P","epi"])]:
            items=wave_features(135,35,sec,10,props)
            self.assertEqual([o["properties"]["kind"] for o in items],expected)
            self.assertEqual(items[-1]["geometry"]["type"],"Polygon")
        self.assertEqual(props,{"name":"test"})


class SeismicMonitorEarlyLayerTests(unittest.TestCase):
    def test_early_layer(self):
        if not _monitor_code(self, "early_layer"):
            return
        from seismic.monitor import early_layer as m
        from unittest.mock import patch
        import jp_quake
        self.assertIs(jp_quake.LAYERS["jp_eew"],m.layer_eew)
        sample=dict(origin_time="20250101000000",latitude="35",longitude="139",depth="10km")
        with patch.object(m,"now_t",return_value="20250101000500") as now,patch.object(m,"eew_at",return_value=sample) as get:
            self.assertEqual(len(m.layer_eew({})["features"]),3)
            now.return_value="20250101000501"
            self.assertEqual(m.layer_eew({})["features"],[])
            now.return_value="20250101000000"
            for e in (None,dict(sample,is_cancel="true"),dict(sample,origin_time="wrong")):
                get.return_value=e
                self.assertEqual(m.layer_eew({})["features"],[])


class SeismicMonitorAlertsTests(unittest.TestCase):
    def test_alerts(self):
        if not _monitor_code(self, "alerts"):
            return
        from seismic.monitor import alerts as m
        from unittest.mock import patch
        out=[]
        base=dict(origin_time="20250401000000",latitude="35",longitude="138",report_id="sample",calcintensity="5弱")
        with patch.object(m,"eew_now") as now:
            for value in (None,dict(base,is_cancel="true"),dict(base,is_training="true"),dict(base,calcintensity="4")):
                now.return_value=value
                m.append_early(out,100)
            self.assertEqual(out,[])
            now.return_value=base
            m.append_early(out,100)
            self.assertEqual(out[0]["id"],"jpeew:sample")
            self.assertIn("5약",out[0]["title"])
            now.return_value=dict(base,alertflg="警報",calcintensity="4")
            m.append_early(out,100)
            self.assertIn("경보",out[1]["title"])


class SeismicMonitorAlertCacheTests(unittest.TestCase):
    def test_alert_cache(self):
        if not _monitor_code(self, "alert_cache"):
            return
        from seismic.monitor import alert_cache as m
        from unittest.mock import patch
        with patch.dict(m.C,eew=(100,"cached")),patch.object(m.time,"time",return_value=102.9) as now,patch.object(m.jp_quake,"now_t",return_value="t"),patch.object(m.jp_quake,"eew_at",side_effect=ValueError()) as get:
            self.assertEqual(m.eew_now(),"cached")
            get.assert_not_called()
            now.return_value=103.0
            self.assertIsNone(m.eew_now())
            self.assertEqual(m.C["eew"],(103,None))
            self.assertIsNone(m.eew_now())
            get.assert_called_once_with("t")
