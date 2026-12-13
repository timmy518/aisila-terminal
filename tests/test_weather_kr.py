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


class WeatherKrQuotaPolicyTests(unittest.TestCase):
    def test_quota_policy(self):
        from weather_kr.quota_policy import LIMIT,STOP,LAB,PER_MINUTE
        for key in ("calls","bytes"):
            self.assertLess(LAB[key],STOP[key])
            self.assertLess(STOP[key],LIMIT[key])
        self.assertLess(LAB["minute"],PER_MINUTE)


class WeatherKrCountersTests(unittest.TestCase):
    def test_counters(self):
        from weather_kr import counters as m
        from collections import deque
        self.assertIsInstance(m.RECENT,deque)
        self.assertIsNot(m.RECENT,m.RECENT_LAB)
        with m.USE_LOCK:
            self.assertIn("calls",m.USE)
            self.assertIn("lab_bytes",m.USE)
            self.assertIn("by",m.USE)


class WeatherKrLedgerTests(unittest.TestCase):
    def test_ledger(self):
        from weather_kr import ledger as m
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        import json
        with TemporaryDirectory() as tmp,patch.object(m,"USAGE_FILE",str(Path(tmp)/"sample.json")), \
             patch.object(m,"SAVED",{"at":0}),patch.object(m,"USE",{"day":""}),patch.object(m,"today",return_value="2025-01-01") as today:
            path=Path(m.USAGE_FILE)
            path.write_text(json.dumps({"day":"2025-01-01","calls":8,"by":{"a":[3,100]}}),encoding="utf-8")
            m._roll()
            self.assertEqual(m.USE["calls"],8)
            self.assertEqual(m.USE["by"]["a"],[3,100])
            today.return_value="2025-01-02"
            m._roll()
            self.assertEqual(m.USE["calls"],0)
            m._save(True)
            self.assertEqual(json.loads(path.read_bytes())["day"],"2025-01-02")
            self.assertNotIn("last_error",json.loads(path.read_bytes()))


class WeatherKrQuotaTests(unittest.TestCase):
    def test_quota(self):
        from weather_kr import quota as m
        from collections import deque
        from unittest.mock import patch
        counters=dict(calls=0,bytes=0,lab_calls=0,lab_bytes=0,refused=0,by={})
        with patch.object(m,"USE",counters),patch.object(m,"_roll"),patch.object(m,"_save") as save, \
             patch.object(m,"RECENT",deque()),patch.object(m,"RECENT_LAB",deque()):
            m.book("sample",True)
            m.spent("sample",30,True)
            self.assertEqual(counters["by"],{"sample":[1,30]})
            self.assertEqual(counters["lab_calls"],1)
            self.assertEqual(counters["lab_bytes"],30)
            save.assert_called_once()
            counters["calls"]=m.STOP["calls"]
            with self.assertRaises(m.KmaError):
                m.book("next")
            self.assertEqual(counters["refused"],1)
            self.assertNotIn("next",counters["by"])


class WeatherKrUsageTests(unittest.TestCase):
    def test_usage(self):
        from weather_kr import usage as m
        from unittest.mock import patch
        import kma
        with patch.object(m,"_roll"),patch.object(m,"conf",return_value="example"), \
             patch.dict(m.USE,by={"a":[1,5],"b":[3,0]},bytes=m.STOP["bytes"]):
            row=kma.usage()
            self.assertEqual(list(row["by"]),["b","a"])
            self.assertTrue(row["stopped"])
            self.assertIs(row["key"],True)
            self.assertNotIn("example",str(row))


class WeatherKrIdleShutdownTests(unittest.TestCase):
    def test_idle_shutdown(self):
        from weather_kr import ledger as m
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from unittest.mock import patch
        import json
        initial={"day":"","calls":0,"bytes":0,"lab_calls":0,"lab_bytes":0,"refused":0,"by":{}}
        with TemporaryDirectory() as tmp,patch.object(m,"USAGE_FILE",str(Path(tmp)/"sample.json")), \
             patch.object(m,"USE",initial),patch.object(m,"SAVED",{"at":0}):
            saved=Path(m.USAGE_FILE)
            before=json.dumps(dict(initial,day="2025-01-01",calls=321)).encode()
            saved.write_bytes(before)
            m._save(True)
            self.assertEqual(saved.read_bytes(),before)
            with patch.object(m,"today",return_value="2025-01-01"):
                m._roll()
                m.USE["calls"]+=1
                m._save(True)
            self.assertEqual(json.loads(saved.read_bytes())["calls"],322)


class WeatherKrTransportTests(unittest.TestCase):
    def test_transport(self):
        from weather_kr import transport as m
        from urllib.parse import urlparse
        self.assertEqual(urlparse(m.HUB).hostname,"apihub.kma.go.kr")
        self.assertTrue(all(s.startswith("/api/") and s.endswith("/") for s in (m.T01,m.CGI)))
        self.assertGreater(m.HUB_GAP,0)
        with m.HUB_LINE:
            self.assertTrue(m.HUB_LINE.locked())


class WeatherKrTextTests(unittest.TestCase):
    def test_text(self):
        from weather_kr.text import text_of,by_space,by_comma
        for encoding in ("utf-8","cp949"):
            self.assertEqual(text_of("관측".encode(encoding)),"관측")
        self.assertEqual(by_space("# comment\n  a  b\n   # other\n\n"),[["a","b"]])
        self.assertEqual(by_comma("a, ,c,=,\n \n # other"),[["a","","c"]])


class WeatherKrValuesTests(unittest.TestCase):
    def test_values(self):
        from weather_kr.values import f,temp,turn
        self.assertEqual(f("1.2"),1.2)
        for value in ("bad",None,"-9","nan"):
            self.assertIsNone(f(value))
        self.assertEqual(temp("-12"),-12.0)
        self.assertIsNone(temp("-99"))
        self.assertIsNone(turn(None))
        self.assertEqual([turn(x) for x in (0,180,270)],[180,0,90])


class WeatherKrTablesTests(unittest.TestCase):
    def test_tables(self):
        from weather_kr.tables import table,odd
        self.assertEqual(table(["a"],[[1]],count=0,note=None,empty=""),{"cols":["a"],"rows":[[1]],"count":0})
        self.assertEqual(odd("source",[[1]]),"")
        self.assertLessEqual(len(odd("a"*500,[])),170)


class WeatherKrHubTests(unittest.TestCase):
    def test_hub(self):
        from weather_kr import hub as m
        from unittest.mock import patch,Mock
        from secrets import token_hex
        value=token_hex(16)
        response=Mock(status_code=200,headers={"Content-Type":"text/plain"})
        response.iter_content.return_value=[b"12",b"34",b"56"]
        with patch.object(m,"HTTP") as client,patch.object(m,"book") as book,patch.object(m,"spent") as spent, \
             patch.object(m,"HUB_LAST",{"at":0}),patch.object(m,"HUB_GAP",0),patch.object(m,"USE",{}), \
             patch.object(m,"conf",return_value=value):
            client.get.return_value=response
            self.assertEqual(m.hub("/sample",tag="test",cap=3),(b"123","text/plain",True))
            book.assert_called_once_with("test",False)
            spent.assert_called_once_with("test",4,False)
            response.close.assert_called_once()
            response.iter_content.return_value=[value.encode()]
            self.assertEqual(m.hub_text("/sample"),"…")
            response.status_code=503
            with self.assertRaises(m.KmaError) as err:
                m.hub("/sample")
            self.assertFalse(value in str(err.exception) or value in m.USE["last_error"])
            self.assertFalse(m.HUB_LINE.locked())


class WeatherKrStationsTextTests(unittest.TestCase):
    def test_stations_text(self):
        from weather_kr.stations_text import parse_stations,place
        table=parse_stations("1 127.12345 35.3 ABC 관측소\n2 181 25 bad\n3 170 91 bad\n4 144 31 ABC")
        self.assertEqual(set(table),{"1","4"})
        self.assertEqual(place("1",{},table)[2],"관측소")
        self.assertEqual(place("4",table)[2],"4")
        self.assertIsNone(place("3",table))


class WeatherKrStationsAirTests(unittest.TestCase):
    def test_stations_air(self):
        from weather_kr.stations_air import parse_air_stations
        import json
        sample={"result":[{"stn_id":10,"lon":128,"lat":35,"stn_ko":"공항"},{"stn_id":11,"lon":128}]}
        self.assertEqual(parse_air_stations(json.dumps(sample)),{"10":[128,35,"공항"]})
        self.assertEqual(parse_air_stations("{"),{})


class WeatherKrStationsTests(unittest.TestCase):
    def test_stations(self):
        from weather_kr import stations as m
        from unittest.mock import patch
        table={"1":[127,35,"관측소"]}
        with patch.object(m,"STN",{"AWS":{"rows":table,"at":1000000}}),patch.object(m,"STN_BAD",{}), \
             patch.object(m.time,"time",return_value=1000000),patch.object(m,"hub_text",side_effect=m.KmaError()) as fetch:
            self.assertEqual(m.stations("AWS"),table)
            fetch.assert_not_called()
            m.STN["AWS"]["at"]=0
            self.assertEqual(m.stations("AWS"),table)
            self.assertEqual(m.stations("AWS"),table)
            fetch.assert_called_once()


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


class WeatherKrObservationsAwsTests(unittest.TestCase):
    def test_aws(self):
        from weather_kr.observations import aws as m
        line="202501011200,1,10,6,0,0,90,-9,-7.5,0,0,10,20,30,50,1,2,-10"
        result=m.parse_aws(line+"\n"+line.replace(",1,",",2,",1),{},{"1":[128,36,"sample"]})
        row,=result["rows"]
        self.assertEqual(result["miss"],1)
        self.assertEqual(row[3:8],[-7.5,50,6,10,190])
        self.assertEqual(len(row),len(result["cols"]))


class WeatherKrObservationsAsosTests(unittest.TestCase):
    def test_asos(self):
        from weather_kr.observations import asos as m
        fields=["202501011200","1","7","6"]+["1"]*42
        fields[-14]="2000"
        fields[-21]="5"
        result=m.parse_asos(" ".join(fields)+"\nshort",{"1":[128,36,"sample"]})
        row,=result["rows"]
        self.assertEqual(row[7:9],[70,250])
        self.assertEqual(row[13:15],[20,5])
        self.assertEqual(m.parse_asos(" ".join(fields),{})["rows"],[])
        self.assertEqual(len(row),len(result["cols"]))


class WeatherKrObservationsVisibilityTests(unittest.TestCase):
    def test_visibility(self):
        from weather_kr.observations import visibility as m
        result=m.parse_vis("202501011200 12 126 36 0 4200 -9 -9 30",{"12":[126,36,"sample"]})
        row,=result["rows"]
        self.assertEqual(row[2:6],["sample",4.2,"안개",30])
        self.assertEqual(m.ww_ko(75),"눈")
        self.assertEqual(m.ww_ko(None),"")
        self.assertEqual(len(row),len(result["cols"]))


class WeatherKrObservationsCloudsTests(unittest.TestCase):
    def test_clouds(self):
        from weather_kr.observations import clouds as m
        result=m.parse_cloud("202501011200,12,126,36,200,800,-9,7",{},{"12":[126,36,"sample"]})
        row,=result["rows"]
        self.assertEqual(row[2:7],["sample",7,200,800,None])
        self.assertEqual(len(row),len(result["cols"]))


class WeatherKrObservationsRoadTests(unittest.TestCase):
    def test_road(self):
        from weather_kr.observations import road as m
        line="202501011200,12,관측소,노선,1,36,126,1,2,-1.5,5000,72,0,0,-3,180,6"
        result=m.parse_road(line+"\n"+line.replace("202501011200","0"))
        row,=result["rows"]
        self.assertEqual(row[:8],[126,36,"관측소","노선",2,-1.5,-3,5])
        self.assertEqual(len(row),len(result["cols"]))


class WeatherKrObservationsDustTests(unittest.TestCase):
    def test_dust(self):
        from weather_kr.observations import dust as m
        result=m.parse_pm10("202501011200,1,32\n202501011100,1,50\n202501011300,1,-9\n202501011300,2,70",{"1":[126,36,"sample"]})
        row,=result["rows"]
        self.assertEqual(row[3],32)
        self.assertEqual(result["miss"],1)
        self.assertEqual(len(row),len(result["cols"]))


class WeatherKrObservationsUvTests(unittest.TestCase):
    def test_uv(self):
        from weather_kr.observations import uv as m
        result=m.parse_uv("TIME 1 B A EUV UVB UVA\n202501011200 1 0 0 1 4 7",{},{"1":[126,36,"sample"]})
        row,=result["rows"]
        self.assertEqual(row[2:5],["sample",4,7])
        self.assertEqual(len(row),len(result["cols"]))


class WeatherKrObservationsNorthTests(unittest.TestCase):
    def test_north(self):
        from weather_kr.observations import north as m
        result=m.parse_nko("202501011200 47001 -5 0 0 1 18 3 0 40 0 10 2 0 0 1 1010",{"1":[126,39,"sample"]})
        row,=result["rows"]
        self.assertEqual(row[3:8],[-5,40,3,180,0])
        self.assertEqual(len(row),len(result["cols"]))


class WeatherKrObservationsBoundsTests(unittest.TestCase):
    def test_bounds(self):
        from weather_kr.observations.bounds import EAST_ASIA
        self.assertEqual(EAST_ASIA,(100,0,165,60))


class WeatherKrObservationsSeaTests(unittest.TestCase):
    def test_sea(self):
        from weather_kr.observations import sea as m
        line="B,202501011200,12,부이,127,35,2.1,270,6,8,10,11,1010,50"
        result=m.parse_sea(line.replace("2.1,","0.5,")+"\n"+line)
        row,=result["rows"]
        self.assertEqual(row[3:9],["해양기상부이",10,2.1,6,270,90])
        self.assertEqual(len(row),len(result["cols"]))


class WeatherKrObservationsShipsTests(unittest.TestCase):
    def test_ships(self):
        from weather_kr.observations import ships as m
        line="202501011200 50 127 35 270 8 2 4 0 -2 0 0 0 0 55 1011 1 12 0 2"
        result=m.parse_kship(line+"\n"+line.replace("1200","1100").replace("127","124")+"\n"+line.replace("50 127 35","51 0 0"))
        row,=result["rows"]
        self.assertEqual(row[:5],[127,35,"관측 선박 50",-2,55])
        self.assertEqual(len(row),len(result["cols"]))


class WeatherKrObservationsGtsShipsTests(unittest.TestCase):
    def test_gts_ships(self):
        from weather_kr.observations import gts_ships as m
        line="202501011200 SHIP 35 127 "+" ".join(["2"]*27)
        result=m.parse_gts_ship(line+"\n"+line.replace("127","80")+"\n"+line.replace("127","130"))
        self.assertEqual([r[0] for r in result["rows"]],[127,130])
        row=result["rows"][0]
        self.assertEqual(row[1:4],[35,"SHIP",2])
        self.assertEqual(len(row),len(result["cols"]))


class WeatherKrObservationsGtsBuoysTests(unittest.TestCase):
    def test_gts_buoys(self):
        from weather_kr.observations import gts_buoys as m
        line="202501011200 51 127 35 0 0 0 90 7 -4 0 0 1010 0 0 0 0 12"
        result=m.parse_gts_buoy(line+"\n"+line.replace("127","180"))
        row,=result["rows"]
        self.assertEqual(row[3:6],[12,-4,7])
        self.assertIsNone(row[9])
        self.assertEqual(m.parse_gts_buoy(line,box=(0,0,1,1))["rows"],[])
        self.assertEqual(len(row),len(result["cols"]))


class WeatherKrObservationsAirportsTests(unittest.TestCase):
    def test_airports(self):
        from weather_kr.observations import airports as m
        line="1 202501011200 650 900 500 400 100 -12 -90 48 10110 10000 0 0 0 0 0 0 0 0 0 180 0 0 32 70 0"
        result=m.parse_amos(line,{"1":[127,35,"sample"]})
        row,=result["rows"]
        self.assertEqual(row[3:8],[650,400,100,-1.2,-9])
        self.assertEqual(row[10:14],[3.2,180,0,7])
        self.assertEqual(len(row),len(result["cols"]))


class WeatherKrObservationsAircraftTests(unittest.TestCase):
    def test_aircraft(self):
        from weather_kr.observations import aircraft as m
        result=m.parse_amdar("202501011200,128,37,1100,-10,270,10,0,0,A,0,AAA,BBB")
        row,=result["rows"]
        self.assertEqual(row[2:9],["AAA→BBB 1100m",1100,-10,5.1,270,90,"상승"])
        self.assertEqual(len(row),len(result["cols"]))


class WeatherKrObservationsUpperTests(unittest.TestCase):
    def test_upper(self):
        from weather_kr.observations import upper as m
        result=m.parse_upper("202501011200 47001 850 0 -5 0 190 3\n202501011200 47001 300 0 -37 0 270 18\n202501011200 47001 150 0 -38 0 180 20",{"1":[127,36,"sample"]})
        row,=result["rows"]
        self.assertEqual(row[3:9],[-5,None,None,-37,None,None])
        self.assertEqual(row[11:16],[18,None,270,90,150])
        self.assertEqual(len(row),len(result["cols"]))


class WeatherKrObservationsWindProfileTests(unittest.TestCase):
    def test_wind_profile(self):
        from weather_kr.observations import wind_profile as m
        result=m.parse_wpf("202501011200 1 680 70 2\n202501011200 1 475 40 7\n202501011200 1 1510 180 8",{"1":[127,35,"sample"]})
        row,=result["rows"]
        self.assertEqual(row[3:12],[7,40,8,180,None,None,None,None,0])
        self.assertEqual(len(row),len(result["cols"]))


class WeatherKrObservationsLightningTests(unittest.TestCase):
    def test_lightning(self):
        from weather_kr.observations import lightning as m
        line="1 2025-01-01 12:00:00 0 sample 127 35 0 -23.5 0 1"
        result=m.parse_lgt(line+"\n"+line.replace("12:00:00","12:00:01"),limit=1)
        row,=result["rows"]
        self.assertEqual(row[3:6],[-23.5,23.5,"대지 방전"])
        self.assertEqual(result["shown"],2)
        self.assertEqual(len(row),len(result["cols"]))


class WeatherKrObservationsQuakesTests(unittest.TestCase):
    def test_quakes(self):
        from weather_kr.observations import quakes as m
        import kma
        result=m.parse_eqk("3 202501011210 1 202501011200 3.1 36 127 시험 지역,최대진도 Ⅳ(가),Ⅲ(나),참고\n문구,수정,=")
        row,=result["rows"]
        self.assertEqual(row[:7],[127,36,"시험 지역",3.1,"최대진도 Ⅳ(가), Ⅲ(나)","국내","참고 문구"])
        self.assertIs(kma.parse_eqk,m.parse_eqk)
        self.assertEqual(len(row),len(result["cols"]))


class WeatherKrObservationsTyphoonsTests(unittest.TestCase):
    def test_typhoons(self):
        from weather_kr.observations import typhoons as m
        names=m.parse_typ_names("2025 1 0 0 0 0 예시")
        rows=[
            "1 2025 1 1 12 0 202501020000 34 129 N 10 970 25 330 160 0 0 0 앞바다",
            "0 2025 1 1 0 0 202501011200 33 128 N 12 970 25 330 160 0 0 0 앞바다",
            "0 2025 1 1 0 0 202501010000 32 127 N 15 970 25 330 160 0 0 0 앞바다",
        ]
        table,geo=m.parse_typ("\n".join(rows),names)
        self.assertEqual(len(table["rows"]),3)
        self.assertEqual(table["rows"][0][-1],"제1호 태풍 예시")
        past,future=geo["features"]
        self.assertEqual(past["geometry"]["coordinates"],[[127,32],[128,33]])
        self.assertEqual(future["geometry"]["coordinates"],[[128,33],[129,34]])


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
