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


class WeatherKrSourcesSurfaceTests(unittest.TestCase):
    def test_surface(self):
        from weather_kr.sources import surface as m
        from unittest.mock import patch
        with patch.object(m,"hub_text",return_value="") as source,patch.object(m,"stations",return_value={}) as lookup:
            self.assertEqual(m.make_aws()["rows"],[])
            self.assertEqual(m.make_asos()["rows"],[])
            self.assertEqual([c.args[2] for c in source.call_args_list],["aws","asos"])
            self.assertEqual([c.args[0] for c in lookup.call_args_list],["AWS","SFC","SFC"])
            self.assertTrue(source.call_args.args[1]["tm"].endswith("00"))


class WeatherKrSourcesVisibilityTests(unittest.TestCase):
    def test_visibility(self):
        from weather_kr.sources import visibility as m
        from unittest.mock import patch
        from datetime import datetime
        with patch.object(m,"hub_text",return_value="") as source,patch.object(m,"stations",return_value={}) as lookup, \
             patch.object(m,"kst_now",return_value=datetime(2025,1,1,10,15)) as now:
            m.make_vis()
            m.make_cloud()
            self.assertEqual([c.args[2] for c in source.call_args_list],["vis","cloud"])
            self.assertEqual([c.args[0] for c in lookup.call_args_list],["AWS","SFC"]*2)
            self.assertEqual(source.call_args.args[1]["tm2"],"202501011015")
            self.assertEqual([c.args for c in now.call_args_list],[(3,),(3,)])


class WeatherKrSourcesRoadsTests(unittest.TestCase):
    def test_roads(self):
        from weather_kr.sources import roads as m
        from unittest.mock import patch
        with patch.object(m,"hub_text",return_value="") as source:
            self.assertFalse(m.make_road()["rows"])
            path,params,tag=source.call_args.args
            self.assertTrue(path.endswith("road_stn_obs.php"))
            self.assertEqual((params["mode"],params["tm1"][-1],tag),("3","0","road"))


class WeatherKrSourcesEnvironmentTests(unittest.TestCase):
    def test_environment(self):
        from weather_kr.sources import environment as m
        from unittest.mock import patch
        with patch.object(m,"hub_text",return_value="") as source,patch.object(m,"stations",return_value={}) as lookup:
            m.make_pm10()
            m.make_uv()
            self.assertEqual([c.args[0] for c in lookup.call_args_list],["SFC","AWS","UV","SFC","AWS"])
            first,second=source.call_args_list
            self.assertEqual(set(first.args[1]),{"tm1","tm2"})
            self.assertTrue(second.args[1]["tm"].endswith("00"))


class WeatherKrSourcesNorthTests(unittest.TestCase):
    def test_north(self):
        from weather_kr.sources import north as m
        from unittest.mock import patch
        from datetime import datetime
        with patch.object(m,"hub_text",return_value="") as source,patch.object(m,"stations",return_value={}), \
             patch.object(m,"kst_now",return_value=datetime(2025,1,1,11)):
            m.make_nko()
            self.assertEqual(source.call_args.args[1]["tm"],"202501010900")


class WeatherKrSourcesMarineTests(unittest.TestCase):
    def test_marine(self):
        from weather_kr.sources import marine as m
        from unittest.mock import patch
        from datetime import datetime
        with patch.object(m,"hub_text",return_value="") as source, \
             patch.object(m,"kst_now",side_effect=[datetime(2025,1,1,10),datetime(2025,1,1,9)]):
            m.make_sea()
            m.make_kship()
            self.assertEqual([c.args[2] for c in source.call_args_list],["sea","kship","kship"])
            self.assertEqual(source.call_args.args[1]["tm"],"202501010900")


class WeatherKrSourcesGtsTests(unittest.TestCase):
    def test_gts(self):
        from weather_kr.sources import gts as m
        from unittest.mock import patch
        with patch.object(m,"hub_text",return_value="") as source:
            m.make_gts_ship()
            m.make_gts_buoy()
            self.assertEqual([c.args[2] for c in source.call_args_list],["gts_ship","gts_buoy"])
            for call in source.call_args_list:
                self.assertEqual(call.kwargs["cap"],6000000)
                self.assertTrue(call.args[1]["tm"].endswith("00"))


class WeatherKrSourcesEventsTests(unittest.TestCase):
    def test_events(self):
        from weather_kr.sources import events as m
        from unittest.mock import patch
        from datetime import datetime
        with patch.object(m,"hub_text",return_value="") as source,patch.object(m,"kst_now",return_value=datetime(2025,1,1)) as now:
            self.assertEqual(m.make_lgt()["rows"],[])
            self.assertEqual(m.make_eqk()["rows"],[])
            self.assertEqual([c.args[2] for c in source.call_args_list],["lgt","eqk"])
            self.assertEqual([c.args for c in now.call_args_list],[(60,),(),(43200,),()])


class WeatherKrSourcesAviationTests(unittest.TestCase):
    def test_aviation(self):
        from weather_kr.sources import aviation as m
        from unittest.mock import patch
        from datetime import datetime
        with patch.object(m,"hub_text",return_value="") as source,patch.object(m,"stations",return_value={}) as lookup, \
             patch.object(m,"utc_now",return_value=datetime(2025,1,1)) as now:
            m.make_amos()
            m.make_amdar()
            lookup.assert_called_once_with("AIR")
            self.assertEqual([c.args[2] for c in source.call_args_list],["amos","amdar"])
            self.assertEqual([c.args for c in now.call_args_list],[(720,60),(-60,60)])


class WeatherKrSourcesUpperTests(unittest.TestCase):
    def test_upper(self):
        from weather_kr.sources import upper as m
        from unittest.mock import patch
        from datetime import datetime
        with patch.object(m,"hub_text",return_value="") as source,patch.object(m,"stations",return_value={}) as lookup, \
             patch.object(m,"utc_now",return_value=datetime(2025,1,1,5)):
            m.make_upper()
            m.make_wpf()
            self.assertEqual([c.args[0] for c in lookup.call_args_list],["UPP","WPF"])
            self.assertEqual([c.args[1]["tm"] for c in source.call_args_list[:2]],["202501010000","202412311200"])


class WeatherKrSourcesTyphoonsTests(unittest.TestCase):
    def test_typhoons(self):
        from weather_kr.sources import typhoons as m
        from unittest.mock import patch
        with patch.object(m,"hub_text",return_value="") as source,patch.object(m,"cached",side_effect=lambda _,ttl,load:load()) as cache:
            result=m.make_typ()
            self.assertEqual(result["points"]["rows"],[])
            self.assertEqual(result["track"]["features"],[])
            self.assertEqual(cache.call_args.args[:2],("kma:typ_names",21600))
            self.assertEqual(source.call_count,2)


class WeatherKrTyphoonLayersTests(unittest.TestCase):
    def test_typhoon_layers(self):
        from weather_kr import typhoon_layers as m
        from unittest.mock import patch
        with patch.object(m,"conf",side_effect=["","",True,True]),patch.object(m,"guarded",return_value={"points":1,"track":2}) as load:
            self.assertEqual(m.live_typ({})["rows"],[])
            self.assertEqual(m.live_typ_track({})["features"],[])
            load.assert_not_called()
            self.assertEqual((m.live_typ({}),m.live_typ_track({})),(1,2))
            a,b=load.call_args_list
            self.assertEqual(a,b)


class WeatherKrCatalogPolicyTests(unittest.TestCase):
    def test_catalog_policy(self):
        from weather_kr.catalog_policy import allowed_params,RE_VALUE,CAPS
        item={"sample":{"a":"","b":"","authKey":""},"params":[["b"],["c"],["ServiceKey"],["bad-name"],[]]}
        self.assertEqual(allowed_params(item),["a","b","c"])
        self.assertTrue(RE_VALUE.fullmatch("한글 2025-01"))
        self.assertFalse(RE_VALUE.fullmatch("x"*81))
        self.assertEqual(CAPS["file"],40000000)


class WeatherKrCatalogTests(unittest.TestCase):
    def test_catalog(self):
        from weather_kr import catalog as m
        from unittest.mock import patch
        with patch.object(m,"CAT",{"mtime":None}):
            catalog=m.catalog()
            self.assertEqual(len(catalog["items"]),658)
            self.assertEqual([row[0] for row in catalog["list"]],list(catalog["items"]))
            self.assertIs(m.catalog()["items"],catalog["items"])


class WeatherKrTablePreviewTests(unittest.TestCase):
    def test_table_preview(self):
        from weather_kr.table_preview import guess_table
        self.assertIsNone(guess_table("# Header\n"))
        self.assertIsNone(guess_table("single"))
        self.assertEqual(guess_table("# a,b,c\n1,2,3,=\n4,5,6,=",1),
                         {"head":["a","b","c"],"rows":[["1","2","3"]],"more":True,"lines":2})
        self.assertEqual(guess_table("# a b\n1 2")["rows"],[["1","2"]])


class WeatherKrUsageRouteTests(unittest.TestCase):
    def test_usage_route(self):
        from weather_kr import usage_route as m
        from unittest.mock import patch
        with patch.object(m,"usage",return_value={"calls":4}) as used:
            self.assertEqual(m.get_usage(),{"calls":4})
            used.assert_called_once()


class WeatherKrCatalogRouteTests(unittest.TestCase):
    def test_catalog_route(self):
        from weather_kr import catalog_route as m
        from unittest.mock import patch
        with patch.object(m,"catalog",return_value={"list":[1],"items":{"a":2}}),patch.object(m,"usage",return_value={"calls":3}):
            self.assertEqual(m.get_catalog(),{"usage":{"calls":3},"items":[1]})


class WeatherKrItemRouteTests(unittest.TestCase):
    def test_item_route(self):
        from weather_kr import item_route as m
        from unittest.mock import patch
        sample=dict(id="1",cat="c",sub="s",group="g",name="sample",kind="text",path="/sample",
                    params=[["tm","date","format"],["authKey","unused",""]],sample={"tm":"20250101"})
        with patch.object(m,"catalog",return_value={"items":{"1":sample}}):
            with self.assertRaises(m.HTTPException) as err:
                m.get_item("2")
            self.assertEqual(err.exception.status_code,404)
            result=m.get_item("1")
            self.assertEqual(result["params"],[["tm","20250101","date","format"]])
            self.assertEqual(set(result["now"]),{"kst","utc"})


class WeatherKrQueryTests(unittest.TestCase):
    def test_query(self):
        from types import SimpleNamespace
        from weather_kr.query import query
        request=SimpleNamespace(query_params={"tm":"2025","long":"a"*81,"unknown":"x","_as":"img"})
        self.assertEqual(query({"sample":{"tm":"","long":""}},request),("img",{"tm":"2025"},["long","unknown"]))


class WeatherKrPreviewTests(unittest.TestCase):
    def test_preview(self):
        from weather_kr import preview as m
        from unittest.mock import patch
        from secrets import token_hex
        import json
        value=token_hex(16)
        with patch.object(m,"usage",return_value={}),patch.object(m,"conf",return_value=value):
            data=m.preview(json.dumps([value]).encode(),"application/json",False,[],False)
            self.assertEqual(data["data"],["…"])
            self.assertEqual(m.preview(b'a b\n1 2',"text/plain",False,[],False)["kind"],"text")
            self.assertEqual(m.preview(b'a\0b',"",False,[],False)["kind"],"file")
            self.assertEqual(m.preview(b'xyz',"image/png",False,[],True)["kind"],"image")


class WeatherKrDownloadTests(unittest.TestCase):
    def test_download(self):
        from weather_kr import download as m
        item={"path":"/sample/data file.bin"}
        response=m.download("1",item,"file",b"data","",False,False)
        self.assertEqual(response.body,b"data")
        self.assertEqual(response.headers["cache-control"],"no-store")
        self.assertIn("1_data_file.bin",response.headers["content-disposition"])
        for mode,cut in [("file",True),("img",False)]:
            with self.assertRaises(m.HTTPException) as err:
                m.download("1",item,mode,b"test","",cut,False)
            self.assertEqual(err.exception.status_code,502)
        self.assertEqual(m.download("1",item,"img",b"data","image/png",False,True).media_type,"image/png")


class WeatherKrResponsesTests(unittest.TestCase):
    def test_responses(self):
        from weather_kr import responses as m
        with m.LAB_LOCK:
            self.assertIsInstance(m.LAB_MEM,dict)
            self.assertTrue(m.LAB_LOCK.locked())


class WeatherKrRequestTests(unittest.TestCase):
    def test_request(self):
        from weather_kr import request as m
        from unittest.mock import patch
        item={"path":"/sample"}
        payload=(b"data","text/plain",False)
        with patch.object(m,"LAB_MEM",{}),patch.object(m,"hub",return_value=payload) as fetch, \
             patch.object(m,"usage",return_value={}),patch.object(m.time,"time",return_value=1200) as clock:
            self.assertEqual(m.request_data("1",item,{"a":"b","c":"d"},"text",""),payload)
            self.assertEqual(m.request_data("1",item,{"c":"d","a":"b"},"text",""),payload)
            fetch.assert_called_once()
            clock.return_value=1321
            m.request_data("1",item,{"a":"b","c":"d"},"text","")
            self.assertEqual(fetch.call_count,2)
            for n in range(10):
                m.request_data(str(n),item,{},"text","")
            self.assertEqual(len(m.LAB_MEM),6)
            fetch.side_effect=m.KmaError("sample")
            self.assertEqual(m.request_data("other",item,{},"text","")["kind"],"error")
            with self.assertRaises(m.HTTPException):
                m.request_data("other",item,{},"text","img")


class WeatherKrCallRouteTests(unittest.TestCase):
    def test_call_route(self):
        from weather_kr import call_route as m
        from unittest.mock import patch
        from types import SimpleNamespace
        with patch.object(m,"catalog",return_value={"items":{"1":{"kind":"file","path":"/sample"}}}), \
             patch.object(m,"request_data",return_value=(b"data","text/plain",False)) as fetch:
            with self.assertRaises(m.HTTPException) as err:
                m.get_call("2",SimpleNamespace(query_params={}))
            self.assertEqual(err.exception.status_code,404)
            self.assertEqual(m.get_call("1",SimpleNamespace(query_params={}))["kind"],"file")
            fetch.assert_not_called()
            self.assertEqual(m.get_call("1",SimpleNamespace(query_params={"_as":"file"})).body,b"data")
            fetch.assert_called_once()


class WeatherKrTsunamiPolicyTests(unittest.TestCase):
    def test_policy(self):
        from weather_kr.tsunami import policy as m
        self.assertEqual((m.TSU_EVERY,m.TSU_MSG_EVERY,m.TSU_MSG_GAP,m.TSU_WINDOW_S),(60,300,180,86400))
        self.assertEqual(m.TSU_LATEST[1]["orderCm"],"L")
        self.assertTrue(m.TSU_MSG.startswith("/api/"))


class WeatherKrTsunamiStateTests(unittest.TestCase):
    def test_state(self):
        from weather_kr.tsunami import state as m
        with m.TSU_LOCK:
            self.assertTrue({"at","ok_at","busy","recs","hold","msgs","msg_for","msg_at"}.issubset(m.TSU))
            self.assertTrue(m.TSU_LOCK.locked())


class WeatherKrTsunamiCleanTests(unittest.TestCase):
    def test_clean(self):
        from weather_kr.tsunami import clean as m
        self.assertEqual(m.tsu_clean("<![CDATA[ 관측 <b>자료</b> &amp; 안내 ]]>"),"관측 자료 & 안내")
        for value in ("-",None,"--","null"):
            self.assertEqual(m.tsu_clean(value),"")
        self.assertNotIn("private",m.tsu_fail(ValueError("private")))
        self.assertIn("sample",m.tsu_fail(m.KmaError("sample")))


class WeatherKrTsunamiTimesTests(unittest.TestCase):
    def test_times(self):
        from weather_kr.tsunami import times as m
        at=m.tsu_epoch("2025-01-01 04:15:33")
        self.assertEqual(at,m.tsu_epoch("202501010415")+33)
        self.assertEqual(m.tsu_epoch("invalid"),0)
        self.assertEqual(m.tsu_when(at,at+1800),"04:15")
        for gap,expected in [(-601,False),(-600,True),(86400,True),(86401,False)]:
            self.assertEqual(m.tsu_current({"issued":at},at+gap),expected)


class WeatherKrTsunamiBulletinsTests(unittest.TestCase):
    def test_bulletins(self):
        from weather_kr.tsunami import bulletins as m
        sample="<info><tmIssue>202501011234</tmIssue><flagLocal>Y</flagLocal><eqkMag>5.2</eqkMag></info>"
        other="<info><tmIssue>202501011237</tmIssue><msgKo>시험</msgKo></info>"
        records,_=m.parse_tsunami("<root>"+sample+other+"</root>")
        self.assertEqual(records[0]["msg"],"시험")
        self.assertEqual(records[1]["mag"],5.2)
        self.assertTrue(records[1]["local"])
        self.assertEqual(m.parse_tsunami("<info>등록된 내용이 없습니다.</info>"),([],"등록된 내용이 없습니다."))
        self.assertEqual(m.parse_tsunami(other.replace("시험","A & B"))[0][0]["msg"],"A & B")


class WeatherKrTsunamiLevelsTests(unittest.TestCase):
    def test_levels(self):
        from weather_kr.tsunami import levels as m
        for record,level in [({"warn":"a","adv":"b"},3),({"adv":"a","warn_off":"b"},2),({"msg":"경보 해제"},0),({"msg":"정보"},1)]:
            self.assertEqual(m.tsu_level(record),level)
            self.assertIn(level,m.TSU_KO)


class WeatherKrTsunamiCoastTests(unittest.TestCase):
    def test_coast(self):
        from weather_kr.tsunami import coast as m
        places=m.tsu_places("강원특별자치도 북부, 부산광역시")
        self.assertEqual([p[0] for p in places],["강원북부","부산"])
        self.assertEqual(m.tsu_places("해당 없음"),[])


class WeatherKrTsunamiMessagesTests(unittest.TestCase):
    def test_messages(self):
        from weather_kr.tsunami import messages as m
        import json
        items=[{"tmFc":"202501010100","ann":"a"},{"tmFc":"202501010200","ann":"b"}]
        self.assertEqual([r["ann"] for r in m.parse_tsunami_msgs(json.dumps({"items":{"item":items}}))],["b","a"])
        self.assertEqual(m.tsu_items({"item":items[0]}),items[:1])
        self.assertEqual(m.parse_tsunami_msgs('{"response":{"header":{"resultCode":"03"}}}'),[])
        for text in ('{"response":{"header":{"resultCode":"99"}}}',"bad"):
            with self.assertRaises(m.KmaError):
                m.parse_tsunami_msgs(text)


class WeatherKrTsunamiDeliveryTests(unittest.TestCase):
    def test_delivery(self):
        from weather_kr.tsunami import delivery as m
        from datetime import datetime
        from unittest.mock import patch
        with patch.object(m,"hub_text",return_value="{}") as send:
            self.assertEqual(m.tsunami_messages(),[])
            query=send.call_args.args[1]
            start,end=(datetime.strptime(query[key],"%Y%m%d") for key in ("fromTmFc","toTmFc"))
            self.assertEqual((end-start).days,1)
            self.assertEqual(send.call_args.kwargs["cap"],2000000)


class WeatherKrTsunamiHoldTests(unittest.TestCase):
    def test_hold(self):
        from weather_kr.tsunami import hold as m
        from unittest.mock import patch
        with patch.object(m,"TSU",{"hold":None}):
            bulletin={"issued":100,"adv":"a"}
            m.tsu_hold([bulletin])
            self.assertIsNot(m.TSU["hold"],bulletin)
            m.tsu_hold([{"issued":110,"msg":"정보"}])
            m.tsu_hold([{"issued":99,"msg":"해제"}])
            self.assertEqual(m.TSU["hold"],bulletin)
            m.tsu_hold([{"issued":120,"msg":"해제"}])
            self.assertIsNone(m.TSU["hold"])


class WeatherKrTsunamiRefreshTests(unittest.TestCase):
    def test_refresh(self):
        from weather_kr.tsunami import refresh as m
        from unittest.mock import patch
        from weather_kr.tsunami.state import TSU
        sample="<info><tmIssue>202501011234</tmIssue><msgKo>시험</msgKo></info>"
        from weather_kr.tsunami.times import tsu_epoch
        now=tsu_epoch("202501011234")
        with patch.dict(TSU,busy=True,recs=None,hold=None,msg_at=0,msg_for=0),patch.object(m.time,"time",return_value=now), \
             patch.object(m,"hub_text",side_effect=[sample,ValueError("private")]),patch.object(m,"tsunami_messages",return_value=[]) as msg:
            m.tsu_run()
            self.assertFalse(TSU["busy"])
            self.assertEqual(TSU["recs"][0]["issued"],now)
            m.tsu_run()
            self.assertEqual(TSU["recs"][0]["issued"],now)
            self.assertIn("ValueError",TSU["error"])
            self.assertNotIn("private",TSU["error"])
            msg.assert_called_once()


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
