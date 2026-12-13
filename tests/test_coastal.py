import unittest


class CoastalSignalsRulesTests(unittest.TestCase):
    def test_rules(self):
        from coastal.signals import rules as m
        import tsunami_gate
        self.assertEqual([m.reach(x) for x in (6.49,6.5,7.1,7.6,7.9)],[-1,100,300,1000,None])
        self.assertEqual(m.WINDOW_S,86400)
        self.assertEqual(tsunami_gate.RULE,m.RULE)


class CoastalSignalsDistanceTests(unittest.TestCase):
    def test_distance(self):
        from coastal.signals.distance import km,num
        self.assertEqual(km(36,127,36,127),0)
        self.assertAlmostEqual(km(38,127,36,129),km(36,129,38,127))
        self.assertAlmostEqual(km(0,179,0,-179),222.39,places=2)
        self.assertIsNone(num("missing"))
        self.assertEqual(num("3.5"),3.5)


class CoastalSignalsOfficialTests(unittest.TestCase):
    def test_official(self):
        import tsunami_gate
        from coastal.signals import official as m
        from unittest.mock import patch
        with patch("kma.tsunami_state",side_effect=[{"official":"sample"},{},ValueError()]), \
             patch("jp_tsunami.tsunami_state",side_effect=[{"level":1},ValueError()]) as secondary:
            self.assertIn("sample",tsunami_gate.official())
            secondary.assert_not_called()
            self.assertIn("일본 기상청",m.official())
            errors=[]
            self.assertEqual(m._official(errors),"")
            self.assertEqual(len(errors),2)


class CoastalSignalsUsgsTests(unittest.TestCase):
    def test_usgs(self):
        from coastal.signals import usgs as m
        from unittest.mock import patch
        record={"cols":["lon","ts","lat","mag","depth"],"rows":[[128,900,37,7,20],[128,850,None,8,60],[128,700,35,"bad",1]]}
        rows,errors=[],[]
        with patch("monitoring.usgs.live_quakes",return_value=record):
            m.collect_usgs(rows,errors)
        self.assertEqual(errors,[])
        self.assertEqual([r["ts"] for r in rows],[900])
        self.assertEqual(rows[0]["depth"],20)


class CoastalSignalsKmaTests(unittest.TestCase):
    def test_kma(self):
        from coastal.signals import kma as m
        from unittest.mock import patch
        rows,errors=[],[]
        with patch("monitoring.kr_quakes.kma_quakes",return_value=([[128,37,"sample",7,"","","",400]],"sample")):
            m.collect_kma(rows,errors)
        self.assertEqual(len(errors),1)
        self.assertIsNone(rows[0]["depth"])
        self.assertEqual(rows[0]["ts"],400)


class CoastalSignalsWarningsTests(unittest.TestCase):
    def test_warnings(self):
        from coastal.signals import warnings as m
        from unittest.mock import patch
        rows,errors=[],[]
        sample={"cols":["lon","lat","kind"],"rows":[[128,37,"호우"],[129,35,"강풍"],[127,38,"풍랑"],[None,36,"풍랑"]]}
        with patch("monitoring.warnings.live_kma_warn",return_value=sample):
            m.collect_warnings(rows,errors)
        self.assertEqual([r["name"] for r in rows],["강풍","풍랑"])
        self.assertFalse(errors)


class CoastalSignalsSourcesTests(unittest.TestCase):
    def test_sources(self):
        from coastal.signals import sources as m
        from unittest.mock import patch
        with patch("monitoring.usgs.live_quakes",side_effect=ValueError("private")),patch("monitoring.kr_quakes.kma_quakes",return_value=([],"")), \
             patch("monitoring.warnings.live_kma_warn",return_value={}),patch.object(m,"_official",return_value="sample"):
            events,weather,official,errors=m._sources()
            self.assertEqual((events,weather,official),([],[],"sample"))
            self.assertEqual(len(errors),1)
            self.assertNotIn("private",errors[0])


class CoastalSignalsCacheTests(unittest.TestCase):
    def test_cache(self):
        from coastal.signals import cache as m
        from unittest.mock import patch
        with patch.object(m,"CACHE",{"at":0}),patch.object(m.time,"time",return_value=1000), \
             patch.object(m,"_sources",return_value=([],[],"sample",[])) as fetch:
            first=m.refresh()
            first["official"]="changed"
            self.assertEqual(m.refresh()["official"],"sample")
            fetch.assert_called_once()
            m.refresh(force=True)
            self.assertEqual(fetch.call_count,2)


class CoastalSignalsBasisTests(unittest.TestCase):
    def test_basis(self):
        from coastal.signals import basis as m
        from unittest.mock import patch
        event=dict(ts=900,lon=127,lat=36,mag=7,src="sample",depth=10,name="example")
        record={"quakes":[event],"official":"official"}
        with patch.object(m,"refresh",return_value=record):
            self.assertEqual(m.basis(36,127,1000),"official")
            record["official"]=""
            self.assertIn("example",m.basis(36,127,1000))
            self.assertEqual(m.basis(40,127,1000),"")
            self.assertEqual(m.basis(36,127,900+m.WINDOW_S+1),"")
            event["depth"]=m.DEPTH_MAX
            self.assertEqual(m.basis(36,127,1000),"")


class CoastalSignalsWeatherTests(unittest.TestCase):
    def test_weather(self):
        from coastal.signals import weather as m
        from unittest.mock import patch
        items=[{"lat":lat,"lon":127,"name":name} for lat,name in [(36.5,"c"),(36.1,"a"),(36.2,"b"),(45,"d")]]
        with patch.object(m,"refresh",return_value={"wx":items}):
            label=m.weather(36,127)
            self.assertTrue(label.startswith("a ("))
            self.assertIn("외 1곳",label)
            self.assertEqual(m.weather(33,127),"")


class CoastalSignalsReportTests(unittest.TestCase):
    def test_report(self):
        from coastal.signals import report as m
        from unittest.mock import patch
        with patch.object(m,"refresh",return_value={"official":"sample","quakes":[{},{}],"wx":[{}],"errors":[]}):
            row=m.status()
            self.assertEqual((row["quakes"],row["wx"],row["official"]),(2,1,"sample"))
            self.assertEqual(row["rule"],m.RULE)


class CoastalTsunamiGateTests(unittest.TestCase):
    def test_tsunami_gate(self):
        import tsunami_gate as m
        from coastal.signals import basis,weather,official,report
        self.assertIs(m.basis,basis.basis)
        self.assertIs(m.weather,weather.weather)
        self.assertIs(m.official,official.official)
        self.assertIs(m.status,report.status)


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


class CoastalKoreaStationsTests(unittest.TestCase):
    def test_stations(self):
        from coastal.korea.stations import STATIONS,SHOW_ONLY
        self.assertEqual(len(STATIONS),18)
        self.assertEqual(len(SHOW_ONLY),2)
        self.assertTrue(SHOW_ONLY.issubset(STATIONS))
        for name,lon,lat in STATIONS.values():
            self.assertTrue(name)
            self.assertTrue(120<lon<135 and 30<lat<40)


class CoastalKoreaClockTests(unittest.TestCase):
    def test_clock(self):
        from coastal.korea import clock as m
        from datetime import datetime
        from unittest.mock import patch
        with patch.object(m,"datetime") as clock:
            clock.now.return_value=datetime(2025,1,1,0,30,tzinfo=m.KST)
            self.assertEqual(m.kday(1),"20241231")
            self.assertEqual(m.kday(),"20250101")
            clock.now.assert_called_with(m.KST)


class CoastalKoreaStateTests(unittest.TestCase):
    def test_state(self):
        from coastal.korea.state import LOCK,STATE
        with LOCK:
            self.assertTrue({"rows","base","base_at","busy","at","error"}.issubset(STATE))


class CoastalKoreaProviderTests(unittest.TestCase):
    def test_provider(self):
        from coastal.korea import provider as m
        from secrets import token_hex
        from unittest.mock import patch
        value=token_hex(16)
        sample=[{"obsrvnDt":"b","bscTdlvHgt":"3.5"},{"obsrvnDt":"a","bscTdlvHgt":0},{"obsrvnDt":"c","bscTdlvHgt":None}]
        with patch.object(m,"HTTP") as client,patch.object(m,"key",side_effect=["",value,value]):
            with self.assertRaises(m.TideError):
                m.fetch("sample","20250101")
            client.get.assert_not_called()
            response=client.get.return_value
            response.status_code=200
            response.json.side_effect=[{"body":{"items":{"item":sample}}},{"header":{"resultCode":"1","resultMsg":value}}]
            self.assertEqual(m.fetch("sample","20250101"),[("a",0),("b",3.5)])
            with self.assertRaises(m.TideError) as err:
                m.fetch("sample","20250101")
            self.assertFalse(value in str(err.exception))


class CoastalKoreaRecentTests(unittest.TestCase):
    def test_recent(self):
        from coastal.korea import recent as m
        from unittest.mock import patch
        with patch.object(m,"kday",side_effect=lambda back=0:1-back),patch.object(m,"fetch",side_effect=[[2],[1],[3]*110]) as fetch:
            self.assertEqual(m.series("sample"),[1,2])
            self.assertEqual(m.series("sample"),[3]*110)
            self.assertEqual([c.args[1] for c in fetch.call_args_list],[1,0,1])


class CoastalKoreaHistoryTests(unittest.TestCase):
    def test_history(self):
        from coastal.korea import history as m
        from unittest.mock import patch
        with patch.object(m,"kday",side_effect=lambda back:back),patch.object(m.time,"sleep"), \
             patch.object(m,"fetch",side_effect=[[("b",2),("a",1)],[("b",3),("c",4)]]) as fetch:
            self.assertEqual(m.baseline_series("sample"),[1,3,4])
            self.assertEqual([c.args[1] for c in fetch.call_args_list],[2,1])


class CoastalKoreaBaselineTests(unittest.TestCase):
    def test_baseline(self):
        from coastal.korea import baseline as m
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from unittest.mock import patch
        with TemporaryDirectory() as tmp,patch.object(m,"BASE_FILE",str(Path(tmp)/"test.json")),patch.object(m,"STATE",{"base":None}), \
             patch.object(m,"STATIONS",{"sample":()}),patch.object(m,"kday",return_value="20250101"),patch.object(m,"calibrate",return_value=1.5), \
             patch.object(m,"baseline_series",return_value=[1]) as source:
            self.assertEqual(m.baseline()["p999"],{"sample":1.5})
            self.assertEqual(m.baseline()["day"],"20250101")
            m.STATE["base"]=None
            self.assertEqual(m.baseline()["p999"]["sample"],1.5)
            source.assert_called_once()


class CoastalKoreaStationTests(unittest.TestCase):
    def test_station(self):
        from coastal.korea import station as m
        from unittest.mock import patch
        from secrets import token_hex
        marker=token_hex(16)
        with patch.object(m,"series",return_value=[("2025-01-01 12:00",25)]) as source,patch.object(m,"residual",return_value=[0,4,-4,4]), \
             patch.object(m.tsunami_gate,"basis",side_effect=["","sample"]) as evidence,patch.object(m.tsunami_gate,"weather",return_value="weather"):
            lookup=lambda code:m.station(code,"example",128,36,{code:2})
            self.assertEqual(lookup("sample")["state"],"anom")
            active=lookup("sample")
            self.assertEqual((active["state"],active["run"],active["wx"]),("over",3,"weather"))
            self.assertEqual(lookup(next(iter(m.SHOW_ONLY)))["state"],"show")
            self.assertEqual(evidence.call_count,2)
            source.side_effect=ValueError(marker)
            row=lookup("sample")
            self.assertFalse(marker in str(row))
            self.assertEqual(row["state"],"nodata")


class CoastalKoreaRefreshTests(unittest.TestCase):
    def test_refresh(self):
        from coastal.korea import refresh as m
        from unittest.mock import patch
        state={"at":0,"base":None,"base_at":0,"busy":True}
        with patch.object(m,"STATE",state),patch.object(m,"STATIONS",{"a":("a",128,37),"b":("b",128,36)}), \
             patch.object(m,"baseline",return_value={"p999":{"a":1}}),patch.object(m.time,"sleep"), \
             patch.object(m,"station",side_effect=[{"error":"unavailable"},{"error":""},{"error":"a"},{"error":"b"}]):
            m.refresh()
            self.assertFalse(state["busy"])
            self.assertEqual(state["error"],"")
            self.assertEqual(set(state["rows"]),{"a","b"})
            m.refresh()
            self.assertEqual(state["error"],"b")


class CoastalKoreaSnapshotTests(unittest.TestCase):
    def test_snapshot(self):
        from coastal.korea import snapshot as m
        from unittest.mock import patch
        state={"at":0,"busy":False,"rows":{"a":{"name":"sample"}},"error":""}
        with patch.object(m,"STATE",state),patch.object(m.threading,"Thread") as worker,patch.object(m.time,"time",return_value=1000):
            self.assertEqual(m.state()["rows"],[{"name":"sample"}])
            self.assertTrue(m.state()["busy"])
            worker.return_value.start.assert_called_once()


class CoastalKoreaSelectionTests(unittest.TestCase):
    def test_selection(self):
        from coastal.korea import selection as m
        from unittest.mock import patch
        with patch.object(m,"state",return_value={"rows":[{"state":"anom"}]}):
            self.assertEqual(m.suspect(),[])
            self.assertEqual(m.suspect(True),[{"state":"anom"}])


class CoastalKoreaLayerTests(unittest.TestCase):
    def test_layer(self):
        from coastal.korea import layer as m
        from unittest.mock import patch
        sample=dict(name="sample",code="a",lon=127,lat=37,tide=20,state="normal",res=2.2,lim=5,run=0,ts=100)
        with patch.object(m,"state",side_effect=[{"rows":[],"error":""},{"rows":[sample],"error":""}]):
            self.assertIn("note",m.layer({}))
            data=m.LAYERS["kr_tide"]({})
            row,=data["rows"]
            self.assertEqual(len(row),len(data["cols"]))
            self.assertEqual(row[2],"+2")
            self.assertEqual(row[-1],"평소")


class CoastalKrTideTests(unittest.TestCase):
    def test_kr_tide(self):
        from coastal import smoothing,residuals
        from coastal.korea import snapshot,selection,layer
        import kr_tide as m
        self.assertIs(m.med3,smoothing.med3)
        self.assertIs(m.residual,residuals.residual)
        self.assertIs(m.suspect,selection.suspect)
        self.assertIs(m.state,snapshot.state)
        self.assertIs(m.LAYERS,layer.LAYERS)


class CoastalIocDirectoryTests(unittest.TestCase):
    def test_directory(self):
        from coastal.ioc.directory import DIR
        from app_paths import BASE
        from pathlib import Path
        self.assertEqual(Path(DIR),Path(BASE)/"atlas_data"/"ioc_tide")


class CoastalIocRulesTests(unittest.TestCase):
    def test_rules(self):
        from coastal.ioc import rules as m
        self.assertEqual(m.BOX,(115,15,165,55))
        self.assertEqual((m.MAX_RATE,m.LIST_FRESH_H,m.LATE_S,m.GAP_FILL,m.EVERY_S),(2,24,1800,6,300))
        self.assertRegex(m.utcday(),r"^\d{4}-\d{2}-\d{2}$")


class CoastalIocLabelsTests(unittest.TestCase):
    def test_labels(self):
        from coastal.ioc import labels as m
        self.assertEqual(m.COUNTRY_KO["Japan"],"일본")
        self.assertEqual(m.NAME_KO["abas"],"아바시리")
        self.assertEqual(m.NAME_KO.get("sample","other"),"other")


class CoastalIocStateTests(unittest.TestCase):
    def test_state(self):
        from coastal.ioc import state as i
        from coastal.korea import state as k
        self.assertIsNot(i.LOCK,k.LOCK)
        self.assertIsNot(i.STATE,k.STATE)
        self.assertIn("list",i.STATE)


class CoastalIocProviderTests(unittest.TestCase):
    def test_provider(self):
        from coastal.ioc import provider as m
        from secrets import token_hex
        from unittest.mock import patch
        value=token_hex(16)
        with patch.object(m,"HTTP") as client,patch.object(m,"key",side_effect=["",value,value]):
            with self.assertRaises(m.TideError):
                m.get("/sample",{})
            client.get.assert_not_called()
            response=client.get.return_value
            response.status_code=403
            with self.assertRaises(m.TideError) as err:
                m.get("/sample",{})
            self.assertFalse(value in str(err.exception))
            response.status_code=200
            response.json.return_value=[{"status":1}]
            self.assertEqual(m.get("/sample",{}),[{"status":1}])


class CoastalIocSelectionTests(unittest.TestCase):
    def test_selection(self):
        from coastal.ioc import selection as m
        from datetime import datetime,timezone
        now=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        sample={"Lon":142.5,"Lat":42,"rate":1,"sensor":"rad","status":1,"lasttime":now,
                "Code":"example","countryname":"Japan","Location":"Sample"}
        row,=m.select_stations([sample,dict(sample,Lon=100),dict(sample,rate=5),dict(sample,sensor="prt"),
                                dict(sample,lasttime="2000-01-01 00:00:00"),dict(sample,lasttime="bad"),dict(sample,status=0)])
        self.assertEqual(row["name"],"Sample")
        self.assertEqual(row["country"],"일본")
        self.assertEqual(m.select_stations({}),[])


class CoastalIocStationsTests(unittest.TestCase):
    def test_stations(self):
        from coastal.ioc import stations as m
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from pathlib import Path
        items=[{"code":"sample"}]
        with TemporaryDirectory() as tmp,patch.object(m,"DIR",tmp),patch.object(m,"STATE",{"list":None}), \
             patch.object(m,"get",side_effect=[[],ValueError()]) as source,patch.object(m,"select_stations",return_value=items):
            self.assertEqual(m.stations(),items)
            self.assertTrue((Path(tmp)/"stations.json").is_file())
            m.STATE["list"]=None
            self.assertEqual(m.stations(),items)
            source.assert_called_once()
            m.STATE["list"]["at"]=0
            self.assertEqual(m.stations(),items)
            self.assertEqual(source.call_count,2)


class CoastalIocReadingsTests(unittest.TestCase):
    def test_readings(self):
        from coastal.ioc.readings import minute_readings
        rows=[{"slevel":2,"stime":"1970-01-01 00:05"},{"slevel":2.5,"stime":"1970-01-01 00:05:50"},
              {"slevel":-999,"stime":"1970-01-01 00:06"},{"slevel":1,"stime":"bad"}]
        self.assertEqual(minute_readings(rows),{5:250.0})
        self.assertEqual(minute_readings({}),{})


class CoastalIocInterpolationTests(unittest.TestCase):
    def test_interpolation(self):
        from coastal.ioc.interpolation import interpolate
        self.assertEqual(interpolate({}),([],None))
        self.assertEqual(interpolate({1:0,7:60}),([0,10,20,30,40,50,60],420))
        self.assertEqual(interpolate({1:0,8:70}),([0]+[None]*6+[70],480))


class CoastalIocSeriesTests(unittest.TestCase):
    def test_series(self):
        from coastal.ioc import series as m
        from unittest.mock import patch
        sample=[{"slevel":1,"stime":"1970-01-01 00:05"},{"slevel":2,"stime":"1970-01-01 00:07"}]
        with patch.object(m,"get",return_value=sample) as source:
            self.assertEqual(m.series({"code":"sample","sensor":"rad"},60),([100,150,200],420))
            self.assertEqual(source.call_args.args[1]["includesensors[]"],"rad")
            m.series({"code":"sample"},60)
            self.assertNotIn("includesensors[]",source.call_args.args[1])


class CoastalIocResidualsTests(unittest.TestCase):
    def test_residuals(self):
        from coastal.ioc.residuals import residual
        self.assertIsNone(residual([1]*105))
        self.assertIsNone(residual([1]*105+[None]))
        values=residual([None]+[1]*106)
        self.assertEqual(len(values),15)
        self.assertTrue(all(abs(x)<1e-8 for x in values))


class CoastalIocBaselineTests(unittest.TestCase):
    def test_baseline(self):
        from coastal.ioc import baseline as m
        from unittest.mock import patch
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as tmp,patch.object(m,"DIR",tmp),patch.object(m,"STATE",{"base":None}),patch.object(m.time,"sleep"), \
             patch.object(m,"utcday",return_value="2025-01-01"),patch.object(m,"series",return_value=([1],1000)) as fetch, \
             patch.object(m,"calibrate",side_effect=[2.1,3.2]):
            items=[{"code":"a"}]
            self.assertEqual(m.baseline(items)["p999"],{"a":2.1})
            items.append({"code":"b"})
            self.assertEqual(m.baseline(items)["p999"],{"a":2.1,"b":3.2})
            m.STATE["base"]=None
            self.assertEqual(m.baseline(items)["tried"],["a","b"])
            self.assertEqual(fetch.call_count,2)


class CoastalIocEmptyTests(unittest.TestCase):
    def test_ioc_empty(self):
        from coastal.ioc import baseline as m
        from unittest.mock import patch
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as tmp,patch.object(m,"DIR",tmp),patch.object(m,"STATE",{"base":None}),patch.object(m,"series") as source:
            self.assertEqual(m.baseline([]).get("p999",{}),{})
            source.assert_not_called()


class CoastalIocStationTests(unittest.TestCase):
    def test_station(self):
        from coastal.ioc import station as m
        from unittest.mock import patch
        from secrets import token_hex
        marker=token_hex(16)
        sample=dict(code="sample",name="sample",country="local",en="sample",lon=127,lat=36)
        with patch.object(m,"series",side_effect=[([1],10),([1],10000),([1],10000),([1],10000),OSError(marker)]), \
             patch.object(m,"residual",side_effect=[None,None,[0,4,-4,4],[0,4,-4,4]]),patch.object(m.time,"time",return_value=10000), \
             patch.object(m.tsunami_gate,"basis",side_effect=["","sample"]),patch.object(m.tsunami_gate,"weather",return_value="weather"):
            rows=[m.station(sample,{"sample":2}) for _ in range(5)]
            self.assertEqual([r["state"] for r in rows],["late","gap","anom","over","nodata"])
            self.assertEqual(rows[3]["run"],3)
            self.assertEqual(rows[3]["wx"],"weather")
            self.assertFalse(marker in str(rows))


class CoastalIocRefreshTests(unittest.TestCase):
    def test_refresh(self):
        from coastal.ioc import refresh as m
        from coastal.ioc import baseline as b
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        state={"busy":True,"base_at":0,"base":None,"rows":{}}
        with TemporaryDirectory() as tmp,patch.object(b,"DIR",tmp),patch.object(b,"STATE",state),patch.object(m,"STATE",state), \
             patch.object(m,"stations",side_effect=[[],[{"code":"sample"}]]),patch.object(m.time,"sleep"), \
             patch.object(m,"station",return_value={"error":""}) as station:
            m.refresh()
            self.assertFalse(state["busy"])
            self.assertEqual(state["error"],"관측소 목록을 받지 못함")
            station.assert_not_called()
            with patch.object(m,"baseline",return_value={"p999":{}}):
                m.refresh()
            self.assertEqual(state["error"],"")
            self.assertEqual(state["rows"],{"sample":{"error":""}})


class CoastalIocSnapshotTests(unittest.TestCase):
    def test_snapshot(self):
        from coastal.ioc import snapshot as m
        from unittest.mock import patch
        state={"busy":False,"at":0,"rows":{"a":{"name":"sample"}},"error":""}
        with patch.object(m,"STATE",state),patch.object(m,"key",side_effect=["",True,True]), \
             patch.object(m.threading,"Thread") as worker,patch.object(m.time,"time",return_value=10000):
            self.assertTrue(m.state()["need"])
            worker.assert_not_called()
            self.assertEqual(m.state()["rows"],[{"name":"sample"}])
            self.assertTrue(m.state()["busy"])
            worker.return_value.start.assert_called_once()


class CoastalIocCandidatesTests(unittest.TestCase):
    def test_candidates(self):
        from coastal.ioc import candidates as m
        from unittest.mock import patch
        with patch.object(m,"state",return_value={"rows":[{"state":"over"}]}):
            self.assertFalse(m.suspect())
            self.assertEqual(m.suspect(True),[{"state":"over"}])


class CoastalIocLayerTests(unittest.TestCase):
    def test_layer(self):
        from coastal.ioc import layer as m
        from unittest.mock import patch
        sample=dict(name="sample",code="a",lon=127,lat=37,tide=20,peak=3,state="normal",res=-2.2,lim=5,run=0,ts=100,en="Sample",country="local")
        with patch.object(m,"state",side_effect=[{"need":True},{"rows":[sample],"error":""}]):
            self.assertEqual(m.layer({})["need"],"ioc_slsmf_key")
            data=m.LAYERS["ioc_tide"]({})
            row,=data["rows"]
            self.assertEqual(len(row),len(data["cols"]))
            self.assertEqual(row[2],"-2")
            self.assertEqual(row[4:7],["sample","local","Sample"])


class CoastalIocTideTests(unittest.TestCase):
    def test_ioc_tide(self):
        from coastal.ioc import residuals,snapshot,candidates,layer
        from coastal import policy
        import ioc_tide as m
        self.assertEqual((m.FACTOR,m.RUN_MIN),(policy.FACTOR,policy.RUN_MIN))
        self.assertIs(m.residual,residuals.residual)
        self.assertIs(m.suspect,candidates.suspect)
        self.assertIs(m.state,snapshot.state)
        self.assertIs(m.LAYERS,layer.LAYERS)


class CoastalJapanGeometryTests(unittest.TestCase):
    def test_geometry(self):
        from coastal.japan.geometry import _valid_area
        data={"name":"sample","bbox":[130,30,135,35],"label":[132,31],"lines":[[[131,32],[132,33]]]}
        self.assertTrue(_valid_area(data))
        for bad in (dict(data,bbox=[0,0,1,1]),dict(data,label=[136,32]),dict(data,lines=[[[132,30],[132,30]]]),dict(data,lines=[])):
            self.assertFalse(_valid_area(bad))


class CoastalJapanAreaFileTests(unittest.TestCase):
    def test_area_file(self):
        from coastal.japan.area_file import _read_areas
        from tempfile import TemporaryDirectory
        from pathlib import Path
        import json
        data={"name":"sample","bbox":[130,30,135,35],"label":[132,31],"lines":[[[131,32],[132,33]]]}
        with TemporaryDirectory() as tmp:
            f=Path(tmp)/"sample.json"
            self.assertEqual(_read_areas(f),{})
            f.write_text("{",encoding="utf-8")
            self.assertEqual(_read_areas(f),{})
            f.write_text(json.dumps({"areas":{"111":data,"112":{},"1133":data}}),encoding="utf-8")
            self.assertEqual(_read_areas(f),{"111":data})


class CoastalJapanAreasTests(unittest.TestCase):
    def test_areas(self):
        from coastal.japan import areas as m
        from unittest.mock import patch
        import main
        import jp_tsunami
        official=m._read_areas(m.AREAS_FILE)
        self.assertEqual(len(official),66)
        with patch.object(m,"AREAS",{"data":None}):
            chosen=jp_tsunami.areas()
            self.assertEqual(set(official),set(chosen))
            self.assertIs(chosen,m.areas())
            for code,item in official.items():
                for key in ("name","label","bbox","lines"):
                    self.assertEqual(item[key],chosen[code][key])
            extra=len(main.app.routes)==86
            if extra:
                self.assertEqual(len(m.AREAS["comparison"]["checked"]),66)
                self.assertTrue(all("공식 GIS" in x["source"] for x in chosen.values()))
            else:
                self.assertEqual(chosen,official)
                self.assertNotIn("comparison",m.AREAS)


class CoastalJapanClientTests(unittest.TestCase):
    def test_client(self):
        from coastal.japan import client as m
        from urllib.parse import urlparse
        self.assertEqual(urlparse(m.TSU_DATA).hostname,"www.jma.go.jp")
        self.assertEqual(m.TSU_LIST,m.TSU_DATA+"list.json")
        self.assertTrue(m.HTTP.headers.get("User-Agent"))


class CoastalJapanStateTests(unittest.TestCase):
    def test_state(self):
        from coastal.japan import state as m
        with m.LOCK:
            self.assertIn("state",m.CACHE)
            self.assertIsNot(m.DETAIL,m.CACHE)


class CoastalJapanCodesTests(unittest.TestCase):
    def test_codes(self):
        from coastal.japan import codes as m
        import jp_tsunami
        self.assertTrue(m.WARN.issubset(m.KIND))
        self.assertNotIn("71",m.WARN)
        self.assertIs(jp_tsunami.EAST_SEA,m.EAST_SEA)
        self.assertIn("110",m.EAST_SEA)
        self.assertEqual(m.ko("欠測"),"결측")
        self.assertEqual(m.ko("sample"),"sample")


class CoastalJapanValuesTests(unittest.TestCase):
    def test_values(self):
        from coastal.japan import values as m
        self.assertEqual(m.items({"a":1}),[{"a":1}])
        self.assertEqual(m.items([1,2]),[1,2])
        self.assertEqual(m.items(None),[])
        self.assertEqual(m.txt({"value":0,"description":"sample"}),"0")
        self.assertEqual(m.txt({"value":"","description":"sample"}),"sample")
        self.assertEqual(m.epoch("1970-01-01T09:00:00+09:00"),0)
        self.assertIsNone(m.epoch("invalid"))
        self.assertEqual(m.kind_of("a_VTSE41_b.json"),"VTSE41")
        self.assertEqual(m.kind_of("sample"),"")


class CoastalJapanHeightsTests(unittest.TestCase):
    def test_heights(self):
        from coastal.japan import heights as m
        for text,want in [("10ｍ超","10m+"),("＜0．2","<0.2m"),({"value":"5"},"5m"),("巨大","거대")]:
            self.assertEqual(m.height_text(text),want)
        self.assertIsNone(m._num("거대"))
        self.assertEqual(m._num("<0.2m"),0.2)


class CoastalJapanDetailTests(unittest.TestCase):
    def test_detail(self):
        from coastal.japan import detail as m
        from unittest.mock import patch
        with patch.object(m,"DETAIL",{}),patch.object(m,"HTTP") as client:
            client.get.return_value.json.return_value={"Head":{"Title":"sample"}}
            a=m.detail("sample.json")
            self.assertIs(a,m.detail("sample.json"))
            client.get.assert_called_once_with(m.TSU_DATA+"sample.json",timeout=15)


class CoastalJapanObservedTests(unittest.TestCase):
    def test_observed(self):
        from coastal.japan.observed import observed
        station={"Name":"sample","Code":"101","FirstHeight":{"ArrivalTime":"2025-01-01T09:00:00+09:00","Initial":"押し"},
                 "MaxHeight":{"TsunamiHeight":"0.3","Condition":"観測中"}}
        item={"Area":{"Name":"area"},"Station":station}
        body={"Body":{"Tsunami":{"Observation":{"Item":item}}}}
        row,=observed(body,"e1")
        self.assertEqual((row["area"],row["code"],row["height"],row["h"]),("area","101","0.3m",0.3))
        self.assertEqual(row["first"],1735689600)
        self.assertEqual(row["cond"],"관측 중")
        item["Station"]=[station,station]
        self.assertEqual(len(observed(body,"e1")),2)


class CoastalJapanEstimatedTests(unittest.TestCase):
    def test_estimated(self):
        from coastal.japan.estimated import estimated
        item={"Area":{"Name":"area"},"FirstHeight":{"Condition":"欠測"},"MaxHeight":{"Condition":"高い"}}
        body={"Body":{"Tsunami":{"Estimation":{"Item":item}}}}
        row,=estimated(body,"e1")
        self.assertEqual((row["name"],row["height"],row["fcond"]),("area","높음","결측"))
        self.assertIsNone(row["h"])
        self.assertEqual(estimated({},"e2"),[])


class CoastalJapanLatestTests(unittest.TestCase):
    def test_latest(self):
        from coastal.japan.latest import latest
        first=dict(eid="a",json="a_VTSE41_1.json",rdt="2025-01-01T01:00:00Z")
        later=dict(first,rdt="2025-01-01T02:00:00Z",ift="取消")
        other=dict(first,json="a_VTSE51_1.json")
        self.assertEqual(latest([later,first,{},other]),{("a","VTSE41"):later,("a","VTSE51"):other})
        self.assertEqual(latest(None),{})


class CoastalJapanActiveTests(unittest.TestCase):
    def test_active(self):
        from coastal.japan.active import active_areas
        area={"Area":{"Name":"sample","Code":"110"},"Category":{"Kind":{"Code":"51"}},"MaxHeight":{"TsunamiHeight":3}}
        body={"Tsunami":{"Forecast":{"Item":[{},area]}}}
        item,=active_areas(body,"e1")
        self.assertEqual((item["code"],item["lvl"],item["height"],item["eid"]),("110",3,"3m","e1"))
        self.assertEqual(active_areas({},"e1"),[])


class CoastalJapanEventsTests(unittest.TestCase):
    def test_events(self):
        from coastal.japan.events import add_event
        st={"events":[]}
        body={"Earthquake":{"Hypocenter":{"Area":{"Name":"sample"}},"Magnitude":{"value":"7.2"}}}
        add_event(st,{"Head":{"Title":"event"}},{"anm":"other"},body,[{"lvl":2},{"lvl":4}],"e1",500,700)
        event,=st["events"]
        self.assertEqual((event["anm"],event["mag"],event["title"],event["top"]),("sample","7.2","event",4))


class CoastalJapanSupplementsTests(unittest.TestCase):
    def test_supplements(self):
        from coastal.japan import supplements as m
        from unittest.mock import patch
        st={"obs":[],"offshore":[],"estimate":[]}
        last={("a","VTSE51"):{"ift":"取消"},("a","VTSE52"):{"json":"example"},("b","VTSE51"):{"json":"other"}}
        with patch.object(m,"detail",return_value={}) as detail,patch.object(m,"observed",return_value=[1]),patch.object(m,"estimated",return_value=[2]):
            m.add_observations(st,last,"a")
            self.assertEqual(st,{"obs":[],"offshore":[1],"estimate":[2]})
            self.assertTrue(all(c.args==("example",) for c in detail.call_args_list))


class CoastalJapanExtentTests(unittest.TestCase):
    def test_extent(self):
        from coastal.japan import extent as m
        from unittest.mock import patch
        geometry={"110":{"bbox":[130,30,131,31],"label":[130.5,30.5]},"999":{"bbox":[140,39,141,40]}}
        areas={"110":{"lvl":3,"kcode":"51","code":"110"},"999":{"lvl":1,"kcode":"71","code":"999"}}
        st={"obs":[{"h":1},{"h":3}],"offshore":[]}
        with patch.object(m,"areas",return_value=geometry):
            m.apply_extent(st,areas)
        self.assertEqual(st["key"],"110:51")
        self.assertEqual(st["east_key"],st["key"])
        self.assertEqual(st["east_bbox"],[130,30,131,31])
        self.assertEqual(st["bbox"],st["east_bbox"])
        self.assertEqual(st["obs"][0]["h"],3)


class CoastalJapanCombineTests(unittest.TestCase):
    def test_combine(self):
        from coastal.japan import combine as m
        from unittest.mock import patch
        now="2025-01-01T00:00:00Z"
        latest={(str(i),"VTSE41"):{"rdt":now,"json":str(i)} for i in range(4)}
        latest[("0","VTSE41")]["ift"]="取消"
        def record(name):
            if name=="1":
                return {"Head":{"ValidDateTime":"2024-12-31T23:55:00Z"}}
            category="62" if name=="2" else "51"
            item={"Area":{"Code":"110"},"Category":{"Kind":{"Code":category}}}
            return {"Body":{"Tsunami":{"Forecast":{"Item":[item]}}}}
        st={"events":[],"error":""}
        with patch.object(m.time,"time",return_value=1735689600),patch.object(m,"detail",side_effect=record) as lookup:
            result=m.combine(st,latest)
            self.assertEqual(result["110"]["lvl"],3)
            self.assertEqual(lookup.call_count,3)
            self.assertEqual(len(st["events"]),2)


class CoastalJapanBulletinsTests(unittest.TestCase):
    def test_bulletins(self):
        import jp_tsunami
        from coastal.japan import bulletins as m
        from unittest.mock import patch
        with patch.object(m,"CACHE",{"state":(0,None)}),patch.object(m.time,"time",return_value=1000) as clock, \
             patch.object(m,"HTTP") as client:
            client.get.return_value.json.side_effect=[ValueError("private"),[]]
            failed=jp_tsunami.tsunami_state()
            self.assertIn("ValueError",failed["error"])
            self.assertNotIn("private",failed["error"])
            clock.return_value=1009
            self.assertIs(m.tsunami_state(),failed)
            clock.return_value=1010
            empty=m.tsunami_state()
            self.assertEqual(empty["areas"],[])
            self.assertEqual(empty["error"],"")
            clock.return_value=1039
            self.assertIs(m.tsunami_state(),empty)
            self.assertEqual(client.get.call_count,2)


class CoastalJapanLayerTests(unittest.TestCase):
    def test_layer(self):
        from coastal.japan import layer as m
        from unittest.mock import patch
        import main
        areas=m.areas()
        code=next(iter(areas))
        record={"code":code,"name":"sample","en":"sample","kcode":"51","kind":"sample","height":"1m","cond":"","arrival":None}
        with patch.object(m,"tsunami_state",return_value={"areas":[{"code":"missing"},record],"error":""}):
            features=m.layer_tsunami({})["features"]
            self.assertEqual([f["geometry"]["coordinates"] for f in features[:-1]],areas[code]["lines"])
            self.assertEqual(features[-1]["geometry"]["coordinates"],areas[code]["label"])
            self.assertEqual(features[-1]["properties"]["b"],"1m")
            self.assertEqual(len(features[-1]["properties"]),10 if len(main.app.routes)==86 else 9)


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


class CoastalJapanRoutesTests(unittest.TestCase):
    def test_routes(self):
        from coastal.japan import routes as m
        from unittest.mock import patch
        with patch.object(m,"tsunami_state",return_value={"level":0}), \
             patch.object(m,"dart_state",side_effect=[[{"mode":"event"},{"mode":"normal"}],ValueError()]):
            self.assertEqual(m.tsunami(),{"jma":{"level":0},"dart":[{"mode":"event"}]})
            self.assertEqual(m.tsunami(),{"jma":{"level":0},"dart":[]})


class CoastalJapanRegistryTests(unittest.TestCase):
    def test_registry(self):
        from coastal.japan.registry import LAYERS
        from coastal.japan.layer import layer_tsunami
        from coastal.buoys.layer import layer_dart
        self.assertEqual(LAYERS,{"jp_tsunami":layer_tsunami,"jp_dart":layer_dart})


class CoastalJpTsunamiTests(unittest.TestCase):
    def test_jp_tsunami(self):
        import jp_tsunami as m
        from coastal.japan import bulletins,areas,registry
        self.assertIs(m.tsunami_state,bulletins.tsunami_state)
        self.assertIs(m.areas,areas.areas)
        self.assertIs(m.LAYERS,registry.LAYERS)
        self.assertEqual([r.path for r in m.router.routes],["/jp/quake/tsunami"])
