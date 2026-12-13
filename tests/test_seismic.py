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


class SeismicMonitorTimesTests(unittest.TestCase):
    def test_times(self):
        if not _monitor_code(self, "times"):
            return
        from seismic.monitor.times import stamp,parse
        import jp_quake
        from datetime import timedelta
        t=parse("20250301000000")
        self.assertEqual(t.utcoffset(),timedelta(hours=9))
        self.assertEqual(stamp(t-timedelta(seconds=1)),"20250228235959")
        self.assertIs(jp_quake.parse,parse)
        with self.assertRaises(ValueError):
            parse("20250230000000")


def _monitor_code(case, name):
    """공개판의 강진 모니터 모듈에 실행 가능한 문장이 남으면 실패한다."""
    import ast
    from pathlib import Path
    import main
    if len(main.app.routes) == 81:
        path = Path(main.__file__).parent / "seismic" / "monitor" / (name + ".py")
        case.assertFalse(ast.parse(path.read_text(encoding="utf-8")).body, name)
        return False
    case.assertEqual(len(main.app.routes), 86)
    return True


class SeismicMonitorStateTests(unittest.TestCase):
    def test_state(self):
        if not _monitor_code(self, "state"):
            return
        from seismic.monitor import state as m
        self.assertEqual(len({id(v) for v in (m.LOCK,m.LINE,m.SLOCK)}),3)
        self.assertEqual(len({id(v) for v in (m.EEW,m.PICS,m.KEEP)}),3)
        with m.LINE:
            self.assertTrue(m.LINE.locked())
            self.assertFalse(m.LOCK.locked())
            self.assertFalse(m.SLOCK.locked())


class SeismicMonitorClientTests(unittest.TestCase):
    def test_client(self):
        if not _monitor_code(self, "client"):
            return
        from seismic.monitor import client as m
        from unittest.mock import patch
        with patch.dict(m.LAST,at=8.0),patch.object(m.time,"time",return_value=8.04),patch.object(m.time,"sleep") as pause,patch.object(m.HTTP,"get") as get:
            self.assertIs(m.get("/sample",2),get.return_value)
            get.assert_called_once_with(m.KMONI+"/sample",timeout=2)
            self.assertAlmostEqual(pause.call_args.args[0],0.08)
            get.side_effect=ValueError("sample address")
            with self.assertRaises(RuntimeError) as exc:
                m.get("/sample")
            self.assertNotIn("sample",str(exc.exception))
            self.assertEqual(m.LAST["at"],8.04)


class SeismicMonitorClockTests(unittest.TestCase):
    def test_clock(self):
        if not _monitor_code(self, "clock"):
            return
        from seismic.monitor import clock as m
        from unittest.mock import patch
        import jp_quake
        self.assertIs(jp_quake.now_t,m.now_t)
        with patch.dict(m.CLOCK,offset=None,at=0.0,error=""),patch.object(m.time,"time",return_value=100.0) as now,patch.object(m,"get") as get:
            get.side_effect=ValueError()
            with self.assertRaises(RuntimeError):
                m.now_t()
            get.side_effect=None
            get.return_value.json.return_value={"latest_time":"2025/01/01 00:00:00"}
            self.assertEqual(m.now_t(),"20241231235959")
            now.return_value+=5
            self.assertEqual(m.now_t(),"20250101000004")
            self.assertEqual(get.call_count,2)
            now.return_value+=11
            get.side_effect=ValueError()
            self.assertEqual(m.now_t(),"20250101000015")
            self.assertTrue(m.CLOCK["error"])
            self.assertEqual(m.CLOCK["at"],106)


class SeismicMonitorEarlyTests(unittest.TestCase):
    def test_early(self):
        if not _monitor_code(self, "early"):
            return
        from seismic.monitor import early as m
        from unittest.mock import patch
        import jp_quake
        self.assertIs(m.eew_at,jp_quake.eew_at)
        with patch.dict(m.EEW,{},clear=True),patch.object(m,"get") as get:
            get.return_value.json.return_value={}
            self.assertIsNone(m.eew_at("1"))
            self.assertIsNone(m.eew_at("1"))
            get.assert_called_once()
            get.return_value.json.return_value={"result":{"status":"success"},"report_time":"sample","unknown":2,"report_num":3}
            row=m.eew_at("2")
            self.assertEqual(set(row),set(m.EEW_FIELDS))
            self.assertEqual(row["report_num"],"3")
            self.assertIs(m.eew_at("2"),row)


class SeismicMonitorPicturesTests(unittest.TestCase):
    def test_pictures(self):
        if not _monitor_code(self, "pictures"):
            return
        from seismic.monitor import pictures as m
        from unittest.mock import patch
        with patch.dict(m.PICS,{},clear=True),patch.object(m,"get") as get:
            get.return_value.status_code=200
            get.return_value.content=b"not a GIF"
            self.assertIsNone(m.picture("rt","20250101000000"))
            self.assertFalse(m.PICS)
            get.return_value.content=b"GIF-test"
            m.PICS.update({("rt",f"{n:014}"):b"old" for n in range(241)})
            self.assertEqual(m.picture("rt","20250101000000"),b"GIF-test")
            self.assertEqual(m.picture("rt","20250101000000"),b"GIF-test")
            self.assertEqual(get.call_count,2)
            self.assertEqual(len(m.PICS),122)
            self.assertNotIn(("rt","00000000000000"),m.PICS)


class SeismicMonitorDistanceTests(unittest.TestCase):
    def test_distance(self):
        if not _monitor_code(self, "distance"):
            return
        from seismic.monitor.distance import km
        a,b=(35,138),(36,139)
        self.assertEqual(km(a,a),0)
        self.assertAlmostEqual(km(a,(36,138)),111.32)
        self.assertAlmostEqual(km(a,b),km(b,a))


class SeismicMonitorThresholdsTests(unittest.TestCase):
    def test_thresholds(self):
        if not _monitor_code(self, "thresholds"):
            return
        from seismic.monitor import thresholds as m
        self.assertEqual((m.NEAR_KM,m.RISE,m.FLOOR,m.MIN_PTS),(60,1,-0.5,3))
        self.assertEqual((m.EVENT_HOLD,m.APART_KM,m.SHOW_FROM),(60,300,0.5))


class SeismicMonitorNeighborsTests(unittest.TestCase):
    def test_neighbors(self):
        if not _monitor_code(self, "neighbors"):
            return
        from seismic.monitor.neighbors import neighbors
        lst=[[0]*4+[lat,lon] for lat,lon in ((35.39,139.19),(35.41,139.21),(36.8,140.6))]
        self.assertEqual(neighbors(lst),[[1],[0],[]])
        self.assertEqual(neighbors([]),[])


class SeismicMonitorStationsTests(unittest.TestCase):
    def test_stations(self):
        if not _monitor_code(self, "stations"):
            return
        from seismic.monitor import stations as m
        from unittest.mock import patch,mock_open
        from pathlib import Path
        import jp_quake
        self.assertEqual(Path(m.POINTS_FILE),Path(jp_quake.__file__).parent/"atlas_data/jp_quake/points.json")
        with patch.dict(m.PTS,list=None,error="",near=None),patch("builtins.open",mock_open(read_data='{"source":"sample","points":[[1,2,3,4,35,139]]}')) as file:
            self.assertEqual(len(m.points()),1)
            self.assertIs(m.PTS["list"],m.points())
            self.assertEqual(m.PTS["near"],[[]])
            self.assertEqual(m.PTS["about"],"sample")
            file.assert_called_once()
        with patch.dict(m.PTS,list=None,error=""),patch("builtins.open",side_effect=OSError("sample")):
            self.assertIsNone(m.points())
            self.assertIn("OSError",m.PTS["error"])
            self.assertNotIn("sample",m.PTS["error"])


class SeismicMonitorColorsTests(unittest.TestCase):
    def test_colors(self):
        if not _monitor_code(self, "colors"):
            return
        from seismic.monitor.colors import scale
        self.assertEqual(scale(0,0,0),0)
        self.assertEqual(scale(250,250,250),0)
        self.assertEqual(scale(10,0,0),0)
        self.assertAlmostEqual(scale(255,0,0),0.890229)
        self.assertGreater(scale(255,255,0),scale(0,0,255))


class SeismicMonitorPixelsTests(unittest.TestCase):
    def test_pixels(self):
        if not _monitor_code(self, "pixels"):
            return
        from seismic.monitor.pixels import read_image
        from PIL import Image
        import io
        with io.BytesIO() as buf,Image.new("RGBA",(2,1)) as pic:
            pic.putpixel((0,0),(255,0,0,255))
            pic.save(buf,"PNG")
            lst=[[0]*6+[x,0] for x in (0,1,2,-1)]
            self.assertEqual(read_image(buf.getvalue(),lst),[5.9,None,None,None])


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


class SeismicMonitorIntensityTests(unittest.TestCase):
    def test_intensity(self):
        if not _monitor_code(self, "intensity"):
            return
        from seismic.monitor.intensity import rt_class
        values=[0.49,0.5,1.5,2.5,3.5,4.5,5,5.5,6,6.5]
        self.assertEqual(list(map(rt_class,values)),["0","1","2","3","4","5약","5강","6약","6강","7"])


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


class SeismicAlertsCriteriaTests(unittest.TestCase):
    def test_criteria(self):
        from seismic.alerts import criteria as m
        self.assertEqual((m.KR_LAND,m.KR_SEA,m.RECENT_S),(3.5,4.0,1800))
        self.assertFalse(m.RE_SEA.search("산악 지역"))
        self.assertTrue(m.RE_SEA.search("인근 해역"))
        self.assertEqual(m.JP_SHINDO,("5-","5+","6-","6+","7"))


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
