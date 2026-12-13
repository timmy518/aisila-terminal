import unittest


class MonitoringCacheTests(unittest.TestCase):
    def test_cache(self):
        from monitoring.cache import MEM, ERRORS, FAILED, cached
        from unittest.mock import Mock, patch
        load = Mock(side_effect=[{"v": 2}, ValueError("test")])
        with patch.dict(MEM), patch.dict(ERRORS), patch.dict(FAILED):
            self.assertEqual(cached("example", 60, load)["v"], 2)
            self.assertEqual(cached("example", 60, load)["v"], 2)
            self.assertEqual(load.call_count, 1)
            self.assertEqual(cached("example", 0, load)["v"], 2)
            self.assertIn("example", ERRORS)


class MonitoringConfigTests(unittest.TestCase):
    def test_config(self):
        from monitoring import config
        from unittest.mock import patch
        with patch.object(config.secret_vault, "is_secret_key", return_value=True), \
             patch.object(config.secret_vault, "get_secret", return_value="synthetic"), \
             patch.object(config, "cached") as cache:
            self.assertEqual(config.conf("example"), "synthetic")
            cache.assert_not_called()


class MonitoringHttpTests(unittest.TestCase):
    def test_http(self):
        from monitoring import http
        from unittest.mock import patch
        with patch.object(http.requests, "get") as get:
            response = http.fetch("test", timeout=7, headers={"Accept": "text/plain"})
            self.assertEqual(get.call_args.kwargs["timeout"], 7)
            self.assertEqual(get.call_args.kwargs["headers"], {"Accept": "text/plain"})
            response.raise_for_status.assert_called_once_with()


class MonitoringRecordsTests(unittest.TestCase):
    def test_records(self):
        from monitoring.records import inside, num, table
        self.assertTrue(inside(175, 2, (160, 0, -160, 5)))
        self.assertFalse(inside(0, 2, (160, 0, -160, 5)))
        self.assertIsNone(num("bad"))
        self.assertEqual(table(["v"], [], need="key"), {"cols": ["v"], "rows": [], "need": "key"})


class MonitoringUsgsTests(unittest.TestCase):
    def test_usgs(self):
        from monitoring import usgs
        from unittest.mock import patch
        feature = {"geometry": {"coordinates": [12, 7, 20]}, "properties": {"time": 9000, "mag": 4}}
        with patch.object(usgs, "fetch") as get, patch.object(usgs, "cached", side_effect=lambda _, ttl, load: load()):
            get.return_value.json.return_value = {"features": [feature]}
            data = usgs.live_quakes({})
            values = dict(zip(data["cols"], data["rows"][0]))
            self.assertEqual([values[k] for k in ("ts", "depth", "mag")], [9, 20, 4])


class MonitoringQuakeCacheTests(unittest.TestCase):
    def test_quake_cache(self):
        from monitoring.quake_cache import C, LOCK
        self.assertIn("kma", C)
        with LOCK:
            self.assertEqual(len(C["kma"]), 3)


class MonitoringKrQuakesTests(unittest.TestCase):
    def test_kr_quakes(self):
        from monitoring import kr_quakes as kr
        from unittest.mock import patch
        with patch.dict(kr.C, {"kma": (0, None, "")}), patch.object(kr.kma, "conf", return_value="") as conf:
            rows, error = kr.kma_quakes()
            self.assertEqual(rows, [])
            self.assertTrue(error)
            self.assertEqual(kr.kma_quakes(), (rows, error))
            conf.assert_called_once()


class MonitoringWarningAreasTests(unittest.TestCase):
    def test_warning_areas(self):
        from monitoring.warning_areas import WRN_AREAS, wrn_place
        names, x, y = WRN_AREAS[0]
        self.assertEqual(wrn_place(names[0]), (x, y))
        self.assertIsNone(wrn_place(""))


class MonitoringWarningRecordsTests(unittest.TestCase):
    def test_warning_records(self):
        from monitoring.warning_records import kma_records, pick, stamp_kst
        records = kma_records('{"data":[{"REG_KO":"A","WRN":"wind"}]}')
        self.assertEqual(pick(records[0], "area"), "A")
        self.assertEqual(stamp_kst("197001010901"), 60)
        self.assertEqual(stamp_kst("invalid"), 0)


class MonitoringWarningsTests(unittest.TestCase):
    def test_warnings(self):
        import tsunami_gate
        from monitoring import warnings, usgs, kr_quakes
        from unittest.mock import patch
        event = {"cols": ["lat", "lon", "mag"], "rows": [[3, 4, 7]]}
        notice = {"cols": ["lat", "lon", "kind"], "rows": [[3, 4, "강풍"], [3, 4, "호우"]]}
        with patch.object(usgs, "live_quakes", return_value=event), \
             patch.object(kr_quakes, "kma_quakes", return_value=([], "")), \
             patch.object(warnings, "live_kma_warn", return_value=notice), \
             patch("coastal.signals.sources._official", return_value=""):
            quakes, weather, _, errors = tsunami_gate._sources()
            self.assertEqual(errors, [])
            self.assertEqual(quakes[0]["mag"], 7)
            self.assertEqual([item["name"] for item in weather], ["강풍"])
        with patch.object(warnings, "conf", return_value=""):
            self.assertEqual(warnings.live_kma_warn({})["rows"], [])


class MonitoringPathsTests(unittest.TestCase):
    def test_paths(self):
        from monitoring.paths import ASSET_DIR, SET_DIR
        from pathlib import Path
        import main
        root = Path(main.__file__).parent
        self.assertEqual(Path(SET_DIR), root / "atlas_data")
        self.assertEqual(Path(ASSET_DIR), root / "atlas_assets")
        self.assertTrue((Path(ASSET_DIR) / "atlas_layers.json").is_file())


class MonitoringBoundsTests(unittest.TestCase):
    def test_bounds(self):
        from monitoring.bounds import bbox
        self.assertEqual(bbox(dict(w="170", s="-12", e="-160", n="20")), [170, -12, -160, 20])
        self.assertIsNone(bbox(dict(w="0")))
        self.assertIsNone(bbox(dict(w="bad", s=0, e=0, n=0)))


class MonitoringDatasetsStorageTests(unittest.TestCase):
    def test_storage(self):
        from monitoring.datasets import storage as s
        from unittest.mock import patch, Mock
        from fastapi import HTTPException
        import tempfile
        import os
        source = Mock(return_value={"rows": [1]})
        with tempfile.TemporaryDirectory() as temp, patch.object(s, "SET_DIR", temp), \
             patch.dict(s.SETS, {"test": (source, 1)}, clear=True), patch.object(s, "BUILDING", set()), \
             patch.object(s, "cached", side_effect=lambda key, ttl, fn: fn()):
            self.assertEqual(s.read_set("test"), {"rows": [1]})
            self.assertFalse(os.path.isfile(s.set_path("test") + ".tmp"))
            source.assert_called_once()
            with self.assertRaises(HTTPException) as error:
                s.ensure_set("absent")
            self.assertEqual(error.exception.status_code, 404)
            os.utime(s.set_path("test"), (10, 10))
            with patch.object(s.threading, "Thread") as worker:
                s.ensure_set("test")
                s.ensure_set("test")
                worker.return_value.start.assert_called_once()
            s._remake("test")
            self.assertFalse(s.BUILDING)
            self.assertEqual(source.call_count, 2)


class MonitoringDatasetsCountriesTests(unittest.TestCase):
    def test_countries(self):
        from monitoring.datasets import countries as c
        from unittest.mock import patch
        props = {"ISO_A2": "-99", "ISO_A2_EH": "ZZ", "NAME": "test", "ADM0_A3": "ZZZ", "LABEL_X": 2.3451}
        feature = {"properties": props, "geometry": {"type": "Polygon", "coordinates": [[[1.234, 2.3451]]]}}
        with patch.object(c, "fetch") as query:
            query.return_value.json.side_effect = [{"features": []}, {"features": [feature]}, {"features": [feature]}]
            row = c.build_countries()["rows"][0]
            self.assertEqual((row[0], row[4], row[-1]), ("ZZ", 2.345, ""))
            self.assertEqual(c.build_countries_poly()["features"][0]["geometry"]["coordinates"], [[[1.23, 2.35]]])


class MonitoringDatasetsPlacesTests(unittest.TestCase):
    def test_places(self):
        from monitoring.datasets import places as p
        from unittest.mock import patch
        rows = [{"properties": {"LONGITUDE": 1, "LATITUDE": 2, "NAME": str(n), "POP_MAX": pop, "ADM0CAP": capital}}
                for n, (pop, capital) in enumerate([(20, 0), (20, 1), (500000, 0)])]
        with patch.object(p, "fetch") as query:
            query.return_value.json.return_value = {"features": rows}
            self.assertEqual([row[2] for row in p.build_places()["rows"]], ["1", "2"])


class MonitoringDatasetsAirportsTests(unittest.TestCase):
    def test_airports(self):
        from monitoring.datasets import airports as a
        from unittest.mock import patch
        with patch.object(a, "fetch") as query:
            query.return_value.content = (b"longitude_deg,latitude_deg,name,iata_code,gps_code,ident,type,iso_country,municipality\n"
                b"1.1,2.2,Sample,XXX,,ZZZZ,large_airport,ZZ,City\n1.1,2.2,Other,YYY,,YYYY,small_airport,ZZ,City")
            self.assertEqual(a.build_airports()["rows"], [[1.1, 2.2, "Sample", "XXX", "ZZZZ", "L", "ZZ", "City"]])


class MonitoringDatasetsPlantsTests(unittest.TestCase):
    def test_plants(self):
        from monitoring.datasets import plants
        from unittest.mock import patch
        with patch.object(plants, "fetch") as query:
            query.return_value.content = (b"longitude,latitude,name,primary_fuel,capacity_mw,country_long\n"
                b"1.2344,4.5678,Example,Wind,10.8,ZZ\n0,,Other,Wind,,ZZ")
            self.assertEqual(plants.build_plants()["rows"], [[1.234, 4.568, "Example", "Wind", 11, "ZZ"]])


class MonitoringDatasetsPortsTests(unittest.TestCase):
    def test_ports(self):
        from monitoring.datasets import ports
        from unittest.mock import patch
        with patch.object(ports, "fetch") as query:
            query.return_value.json.return_value = {"ports": [{"longitude": "2-30-00W", "latitude": "1-15-00S"}, {}]}
            self.assertEqual(ports.build_ports()["rows"][0][:2], [-2.5, -1.25])


class MonitoringDatasetsCablesTests(unittest.TestCase):
    def test_cables(self):
        from monitoring.datasets import cables as c
        from unittest.mock import patch
        import main
        with patch.object(c, "fetch") as query:
            query.return_value.json.return_value = {"features": [{}]}
            self.assertEqual(c.build_cables()["features"], [])
            self.assertEqual(c.build_landing()["rows"], [])
            self.assertEqual(query.call_count, 2 if len(main.app.routes) == 86 else 0)


class MonitoringDatasetsWikidataTests(unittest.TestCase):
    def test_wikidata(self):
        from monitoring.datasets import wikidata as w
        from unittest.mock import patch
        with patch.object(w.requests, "get") as query:
            query.return_value.json.return_value = {"results": {"bindings": [{"x": {"value": "test"}}]}}
            self.assertEqual(w.sparql("test"), [{"x": "test"}])
        self.assertEqual(w._point("Point(-1.00001 2.34561)"), (-1, 2.3456))
        self.assertIsNone(w._point("invalid"))


class MonitoringDatasetsInstitutionsTests(unittest.TestCase):
    def test_institutions(self):
        from monitoring.datasets import institutions as i
        from unittest.mock import patch
        item = {"x": "test/sample", "en": "Example", "coord": "Point(0 0)"}
        with patch.object(i, "GOV_KINDS", [("sample", "test")]), patch.object(i, "sparql", return_value=[item, {}, item]), \
             patch.object(i.time, "sleep"):
            self.assertEqual(i.build_gov()["rows"], [[0, 0, "Example", "test", "", "sample"]])


class MonitoringDatasetsResourcesTests(unittest.TestCase):
    def test_resources(self):
        from monitoring.datasets import resources as r
        from unittest.mock import patch
        item = {"x": "test/sample", "en": "Example", "coord": "Point(0 0)"}
        with patch.object(r, "RES_KINDS", [("sample", "test")]), patch.object(r, "sparql", return_value=[item, item]), \
             patch("time.sleep"):
            self.assertEqual(len(r.build_resources()["rows"]), 1)


class MonitoringDatasetsEmbassiesTests(unittest.TestCase):
    def test_embassies(self):
        from monitoring.datasets import embassies as e
        from unittest.mock import Mock, patch
        response = Mock(status_code=200)
        response.json.return_value = {"elements": [{"tags": {"name": "example", "name:ko": "견본", "country": "zz", "target": "yy"},
                                                   "center": {"lon": 1, "lat": 2}}, {}]}
        with patch.object(e.requests, "post", side_effect=[OSError(), response]):
            self.assertEqual(e.build_embassies()["rows"], [[1, 2, "견본", "ZZ", "YY"]])


class MonitoringDatasetsPeopleTests(unittest.TestCase):
    def test_people(self):
        from monitoring.datasets import people as p
        from unittest.mock import patch
        with patch.object(p, "read_set", return_value={"rows": []}), patch.object(p, "sparql", return_value=[]), patch("time.sleep"):
            result = p.build_people()
            self.assertEqual(len(result["cols"]), 9)
            self.assertEqual(result["rows"], [])


class MonitoringDatasetsSanctionsTests(unittest.TestCase):
    def test_sanctions(self):
        from monitoring.datasets import sanctions as s
        from unittest.mock import patch
        with patch.object(s, "fetch") as read, patch.object(s.requests, "get", side_effect=OSError()), patch("builtins.print"):
            read.return_value.content = b"type,risk,caption\nOTHER,,Sample"
            self.assertEqual(s.build_sanctions(), {"imo": {}, "reg": {}, "mmsi": {}})


class MonitoringCamerasCatalogTests(unittest.TestCase):
    def test_catalog(self):
        from monitoring.cameras.catalog import build_cams
        from unittest.mock import Mock, patch
        def serve(url, **options):
            if "JamCam" not in url:
                raise RuntimeError()
            result = Mock()
            result.json.return_value = [{"additionalProperties": [{"key": "imageUrl", "value": "test"}], "lon": 1, "lat": 2}]
            return result
        with patch("requests.get", side_effect=serve), patch("builtins.print"):
            data = build_cams()
            self.assertEqual(len(data["errors"]), 7)
            self.assertEqual([row[-1] for row in data["rows"]], ["GB"])


class MonitoringCamerasUsaTests(unittest.TestCase):
    def test_usa(self):
        from monitoring.cameras import usa as provider
        from unittest.mock import patch
        rows = []
        with patch.object(provider, "fetch") as query:
            query.return_value.json.return_value = {'sample': {'A': [{'latitude': 2, 'longitude': 1, 'url': 'sample', 'format': 'M3U8'}]}}
            provider.usa(rows)
        self.assertEqual(len(rows), 1)
        self.assertEqual((rows[0][:2], rows[0][3], rows[0][-1]), ([1, 2], "hls", "US"))


class MonitoringCamerasLondonTests(unittest.TestCase):
    def test_london(self):
        from monitoring.cameras import london as provider
        from unittest.mock import patch
        rows = []
        with patch.object(provider, "fetch") as query:
            query.return_value.json.return_value = [{'additionalProperties': [{'key': 'imageUrl', 'value': 'sample'}], 'lon': 1, 'lat': 2}, {'additionalProperties': [{'key': 'available', 'value': 'false'}, {'key': 'imageUrl', 'value': 'sample'}]}]
            provider.london(rows)
        self.assertEqual(len(rows), 1)
        self.assertEqual((rows[0][:2], rows[0][3], rows[0][-1]), ([1, 2], "img", "GB"))


class MonitoringCamerasFinlandTests(unittest.TestCase):
    def test_finland(self):
        from monitoring.cameras import finland as provider
        from unittest.mock import patch
        rows = []
        with patch.object(provider, "fetch") as query:
            query.return_value.json.return_value = {'features': [{'properties': {'presets': [{'inCollection': True, 'id': 'test'}]}, 'geometry': {'coordinates': [1, 2]}}]}
            provider.finland(rows)
        self.assertEqual(len(rows), 1)
        self.assertEqual((rows[0][:2], rows[0][3], rows[0][-1]), ([1, 2], "img", "FI"))


class MonitoringCamerasHongkongTests(unittest.TestCase):
    def test_hongkong(self):
        from monitoring.cameras import hongkong as provider
        from unittest.mock import patch
        rows = []
        with patch.object(provider, "fetch") as query:
            query.return_value.content = b'<image><latitude>2</latitude><longitude>1</longitude><url>sample</url></image>'
            provider.hongkong(rows)
        self.assertEqual(len(rows), 1)
        self.assertEqual((rows[0][:2], rows[0][3], rows[0][-1]), ([1, 2], "img", "HK"))


class MonitoringCamerasNewzealandTests(unittest.TestCase):
    def test_newzealand(self):
        from monitoring.cameras import newzealand as provider
        from unittest.mock import patch
        rows = []
        with patch.object(provider, "fetch") as query:
            query.return_value.json.return_value = {'response': {'camera': [{'latitude': 2, 'longitude': 1, 'imageUrl': 'sample'}, {'latitude': 1, 'offline': True, 'imageUrl': 'sample'}]}}
            provider.newzealand(rows)
        self.assertEqual(len(rows), 1)
        self.assertEqual((rows[0][:2], rows[0][3], rows[0][-1]), ([1, 2], "img", "NZ"))


class MonitoringCamerasIcelandTests(unittest.TestCase):
    def test_iceland(self):
        from monitoring.cameras import iceland as provider
        from unittest.mock import patch
        rows = []
        with patch.object(provider, "fetch") as query:
            query.return_value.json.return_value = [{'Breidd': 2, 'Lengd': 1, 'Slod': 'test'}]
            provider.iceland(rows)
        self.assertEqual(len(rows), 1)
        self.assertEqual((rows[0][:2], rows[0][3], rows[0][-1]), ([1, 2], "img", "IS"))


class MonitoringCamerasCanadaBcTests(unittest.TestCase):
    def test_canada_bc(self):
        from monitoring.cameras import canada_bc as provider
        from unittest.mock import patch
        rows = []
        with patch.object(provider, "fetch") as query:
            query.return_value.json.return_value = {'webcams': [{'location': {'coordinates': [1, 2]}, 'links': {'imageDisplay': '/sample'}}]}
            provider.canada_bc(rows)
        self.assertEqual(len(rows), 1)
        self.assertEqual((rows[0][:2], rows[0][3], rows[0][-1]), ([1, 2], "img", "CA"))


class MonitoringCamerasSpainTests(unittest.TestCase):
    def test_spain(self):
        from monitoring.cameras import spain as provider
        from unittest.mock import patch
        rows = []
        with patch.object(provider, "fetch") as query:
            query.return_value.content = b'<a:device><n:latitude>2</n:latitude><n:longitude>1</n:longitude><n:deviceUrl>sample</n:deviceUrl></a:device>'
            provider.spain(rows)
        self.assertEqual(len(rows), 1)
        self.assertEqual((rows[0][:2], rows[0][3], rows[0][-1]), ([1, 2], "img", "ES"))


class MonitoringDatasetsRegistryTests(unittest.TestCase):
    def test_registry(self):
        from monitoring.datasets import registry as r
        from monitoring.datasets.storage import SETS
        from unittest.mock import patch
        import main
        with patch.dict(SETS, clear=True):
            r.register_datasets()
            expected = dict(SETS)
            r.register_datasets()
            self.assertEqual(SETS, expected)
            self.assertEqual(SETS["airports"][1], 60)
            self.assertEqual(SETS["sanctions"][1], 7)
            for item in ("cables", "landing"):
                self.assertEqual(item in SETS, len(main.app.routes) == 86)


class MonitoringTrafficNationalTests(unittest.TestCase):
    def test_national(self):
        from monitoring.traffic import national as n
        from unittest.mock import patch
        with patch.object(n.its_quota, "take") as take, patch.object(n.requests, "get") as get:
            get.return_value.status_code = 200
            self.assertIs(n.its("sample", "dummy", start=4), get.return_value)
            take.assert_called_once_with("map", "sample")
            self.assertEqual(get.call_args.kwargs["params"]["start"], 4)
            get.side_effect = RuntimeError("private")
            with self.assertRaises(RuntimeError) as failure:
                n.its("sample", "dummy")
            self.assertNotIn("private", str(failure.exception))
            take.side_effect = n.its_quota.QuotaStop("stop")
            with self.assertRaises(n.its_quota.QuotaStop):
                n.its("sample", "dummy")
            self.assertEqual(get.call_count, 2)


class MonitoringTrafficEventsTests(unittest.TestCase):
    def test_events(self):
        from monitoring.traffic import events as e
        from unittest.mock import patch
        with patch.object(e, "cached", side_effect=lambda key, ttl, fn: fn()), patch.object(e, "its") as send:
            rows = [{"name": "test"}]
            for response in [{"body": {"items": rows}}, {"response": {"body": {"data": {"item": rows[0]}}}}]:
                send.return_value.json.return_value = response
                self.assertEqual(e.its_events("dummy"), rows)
            send.return_value.json.side_effect = ValueError()
            send.return_value.content = b"<items><item><name>test</name></item></items>"
            self.assertEqual(e.its_events("dummy"), rows)


class MonitoringTrafficMessagesTests(unittest.TestCase):
    def test_messages(self):
        from monitoring.traffic.messages import event_text
        self.assertEqual(event_text("알림", "도로"), ("", "", "", "알림"))
        self.assertEqual(event_text("<작업>::도로::가::나::2차로::안내", "도로"),
                         ("작업", "도로", "2차로", "가 → 나 · 안내"))
        self.assertEqual(event_text("<작업>::가::나", ""), ("작업", "", "", "가 나"))


class MonitoringTrafficRowsTests(unittest.TestCase):
    def test_rows(self):
        from monitoring.traffic.rows import incident_rows, INCIDENT_COLS
        from datetime import datetime, timezone, timedelta
        now = datetime(2026, 1, 8, 11, tzinfo=timezone(timedelta(hours=9))).timestamp()
        good = dict(coordX=127, coordY=37.5, startDate="20260108103000", roadName=" 예시  도로 ",
                    eventType="교통사고", message="사고", roadDrcType="기점")
        items = [good, dict(good, coordX=None), dict(good, coordY=40), dict(good, endDate="20260108105000"),
                 dict(good, message="포트홀"), dict(good, eventType="공사"), dict(good, startDate="20251101000000", endDate="20260107120000")]
        acc, = incident_rows(items, True, now)
        work, = incident_rows(items, False, now)
        self.assertEqual(len(acc), len(INCIDENT_COLS))
        self.assertEqual(acc[3:6], ["교통사고", "예시 도로", "기점 방향"])
        self.assertEqual(work[3], "공사")


class MonitoringTrafficLayersTests(unittest.TestCase):
    def test_layers(self):
        from monitoring.traffic import layers as l
        from unittest.mock import patch
        with patch.object(l, "conf", return_value=None) as conf, patch.object(l, "its_events", return_value=[1]) as get, \
             patch.object(l, "incident_rows", return_value=[]) as rows:
            self.assertEqual(l.live_incidents_kr({})["need"], "its_kr_key")
            get.assert_not_called()
            conf.return_value = "dummy"
            l.live_incidents_kr({})
            l.live_roadworks_kr({})
            self.assertEqual([c.args for c in rows.call_args_list], [([1], True), ([1], False)])


class MonitoringTrafficFeedsTests(unittest.TestCase):
    def test_feeds(self):
        from monitoring.traffic import feeds as f
        from unittest.mock import patch, Mock
        with patch.object(f, "conf", return_value=None) as conf:
            self.assertEqual(f.live_disaster_kr({})["rows"], [])
            self.assertEqual(f.live_hazmat_kr({})["need"], "its_kr_key")
            conf.return_value = "dummy"
            with self.assertRaisesRegex(RuntimeError, "offline"):
                f._its_layer([], Mock(side_effect=f.its_feeds.FeedError("offline")))


class MonitoringTrafficUsageTests(unittest.TestCase):
    def test_usage(self):
        from monitoring.traffic import usage as u
        from unittest.mock import patch
        with patch.object(u.its_feeds, "status", return_value={"feed": 2}), patch.object(u.its_quota, "status", return_value={"left": 4}):
            self.assertEqual(u.get_its_usage(), {"left": 4, "feed": 2})


class MonitoringTrafficCategoriesTests(unittest.TestCase):
    def test_categories(self):
        from monitoring.traffic.categories import acc_kind
        self.assertEqual(acc_kind("A04", "사고"), "공사")
        self.assertEqual(acc_kind("", "추돌 사고"), "교통사고")
        self.assertEqual(acc_kind("OTHER", ""), "OTHER")
        self.assertEqual(acc_kind("", ""), "돌발")


class MonitoringTrafficSeoulHttpTests(unittest.TestCase):
    def test_seoul_http(self):
        from monitoring.traffic import seoul_http as h
        from unittest.mock import patch
        with patch.object(h.requests, "get") as send:
            send.return_value.status_code = 200
            send.return_value.content = b"data-for-example"
            self.assertEqual(h.seoul_raw("example", "service"), "data-for-…")
            send.return_value.status_code = 404
            with self.assertRaises(RuntimeError) as error:
                h.seoul_raw("example", "service")
            self.assertNotIn("example", str(error.exception))
            send.side_effect = ValueError("example")
            with self.assertRaises(RuntimeError) as error:
                h.seoul_raw("example", "service")
            self.assertNotIn("example", str(error.exception))


class MonitoringTrafficSeoulDataTests(unittest.TestCase):
    def test_seoul_data(self):
        from monitoring.traffic import seoul_data as d
        from unittest.mock import patch
        with patch.object(d, "seoul_raw") as send:
            send.side_effect = ['{"items": {"row": [{"v": "1"}]}}', '<items><row><v> 1 </v></row></items>',
                                '<items2><RESULT><CODE>X</CODE><MESSAGE>empty</MESSAGE></RESULT></items2>', 'bad']
            for _ in range(2):
                self.assertEqual(d.seoul("example", "items")["row"], [{"v": "1"}])
            with self.assertRaisesRegex(RuntimeError, "empty"):
                d.seoul("example", "items")
            with self.assertRaises(RuntimeError):
                d.seoul("example", "items")


class MonitoringTrafficCoordinatesTests(unittest.TestCase):
    def test_coordinates(self):
        from monitoring.traffic.coordinates import seoul_point, tm_to_wgs84
        lon, lat = tm_to_wgs84(200000, 500000)
        self.assertAlmostEqual(lon, 127)
        self.assertAlmostEqual(lat, 38)
        self.assertEqual(seoul_point("127.000001", 37.5), (127, 37.5))
        self.assertIsNone(seoul_point(0, 0))
        self.assertIsNone(seoul_point("bad", None))
        self.assertAlmostEqual(seoul_point(200000, 450000)[0], 127)


class MonitoringTrafficSeoulCacheTests(unittest.TestCase):
    def test_seoul_cache(self):
        from monitoring.traffic import seoul_cache as c
        from unittest.mock import patch
        with patch.object(c, "conf", return_value=None) as conf, patch.object(c, "cached") as cache, patch.object(c, "seoul") as read:
            self.assertIsNone(c.seoul_acc_box())
            cache.assert_not_called()
            conf.side_effect = [None, "demo"]
            cache.side_effect = lambda name, ttl, call: call()
            self.assertIs(c.seoul_acc_box(), read.return_value)
            self.assertEqual(cache.call_args.args[:2], ("seoul_acc_raw", 120))
            read.assert_called_once_with("demo", "AccInfo", 1, 1000, "xml")


class MonitoringTrafficSeoulLayerTests(unittest.TestCase):
    def test_seoul_layer(self):
        from monitoring.traffic import seoul_layer as l
        from unittest.mock import patch
        sample = {"GRS80TM_X": 127, "GRS80TM_Y": 37.5, "ACC_TYPE": "A04", "acc_info": "  작업  중 "}
        rows = [sample, {}, dict(sample, exp_clr_date="20200101", exp_clr_time="0930")]
        with patch.object(l, "seoul_acc_key", return_value="demo"), patch.object(l, "seoul_acc_box", return_value={"row": rows}), \
             patch.object(l, "cached", side_effect=lambda key, ttl, call: call()), patch.object(l, "seoul_raw", return_value="x" * 5000), \
             patch.object(l.time, "time", return_value=1700000000):
            data = l.live_seoul_acc({})
            row, = data["rows"]
            self.assertEqual((data["lost"], row[2]), (1, "공사 · 작업 중"))
            self.assertEqual(len(l.live_seoul_acc({"raw": "1"})["raw"]), 4000)


class MonitoringCamerasKoreaTests(unittest.TestCase):
    def test_korea(self):
        from monitoring.cameras import korea as c
        from unittest.mock import patch
        with patch.object(c, "conf", return_value="demo"), patch.object(c, "its") as request, \
             patch.object(c, "cached", side_effect=lambda key, ttl, call: call()):
            self.assertEqual(c.live_cams_kr({"w": 10, "s": 20, "e": 11, "n": 21})["rows"], [])
            request.assert_not_called()
            request.return_value.json.return_value = {"response": {"data": {"coordx": 127, "coordy": 37.5, "cctvurl": "sample"}}}
            result = c.live_cams_kr({"w": 125, "s": 35, "e": 130, "n": 39})
            self.assertEqual([r[3:5] for r in result["rows"]], [["hls", "sample"]] * 2)
            self.assertEqual([c.kwargs["type"] for c in request.call_args_list], ["ex", "its"])


class MonitoringCamerasWindyTests(unittest.TestCase):
    def test_windy(self):
        from monitoring.cameras import windy as w
        from unittest.mock import patch
        with patch.object(w, "conf", return_value="demo"), patch.object(w, "fetch") as request, \
             patch.object(w, "cached", side_effect=lambda key, ttl, fn: fn()):
            request.return_value.json.return_value = {"webcams": [{}, {"location": {"latitude": 10, "longitude": 20},
                                                   "images": {"current": {"thumbnail": "sample"}}}]}
            for start, end in [(-1, 10), (999, 250)]:
                row, = w.live_cams_windy({"r": str(start)})["rows"]
                self.assertEqual(row[:5], [20, 10, "", "img", "sample"])
                self.assertTrue(request.call_args.kwargs["params"]["nearby"].endswith("," + str(end)))


class MonitoringWeatherCurrentTests(unittest.TestCase):
    def test_current(self):
        from monitoring.weather import current as c
        from unittest.mock import patch
        with patch.object(c, "fetch") as request, patch.object(c, "cached", side_effect=lambda key, ttl, fn: fn()):
            request.return_value.json.side_effect = [{"current": {"wind": 12}}, {}]
            self.assertEqual(c.live_weather({"lat": "37.101", "lon": "127.208"}), {"wind": 12})
            self.assertEqual(request.call_args.kwargs["params"]["longitude"], 127.21)
            self.assertEqual(c.live_weather({}), {})


class MonitoringLocationsSearchTests(unittest.TestCase):
    def test_search(self):
        from monitoring.locations import search as s
        from unittest.mock import patch
        with patch.object(s, "fetch") as request, patch.object(s, "cached", side_effect=lambda key, ttl, fn: fn()):
            self.assertFalse(s.live_search({"q": " x "})["rows"])
            request.assert_not_called()
            request.return_value.json.return_value = {"features": [{"geometry": {"coordinates": [1, 2]},
                "properties": {"name": "A", "city": "A", "country": "B", "osm_value": "city"}}]}
            info, = s.live_search({"q": "x" * 80})["rows"]
            self.assertEqual(info, {"name": "A", "note": "B", "lon": 1, "lat": 2, "kind": "city"})
            self.assertEqual(request.call_args.kwargs["params"]["q"], "x" * 60)


class MonitoringAccessSettingsTests(unittest.TestCase):
    def test_settings(self):
        from monitoring.access import settings as s
        from fastapi import HTTPException
        from unittest.mock import patch
        name = next(iter(s.KEYS))
        with patch.object(s.secret_vault, "set_secret") as write, patch.dict(s.MEM, {"settings": "previous"}):
            for bad in [{"name": "missing"}, {"name": name, "value": "x y"}, {"name": name, "value": "x" * 513}]:
                with self.assertRaises(HTTPException) as error:
                    s.put_key(bad)
                self.assertEqual(error.exception.status_code, 400)
            write.assert_not_called()
            self.assertEqual(s.put_key({"name": name, "value": " sample "}), {"ok": True, "name": name, "set": True})
            write.assert_called_once_with(name, "sample")
            self.assertNotIn("settings", s.MEM)
            self.assertFalse(s.put_key({"name": name, "value": ""})["set"])


class MonitoringDatasetsRoutesTests(unittest.TestCase):
    def test_routes(self):
        from monitoring.datasets import routes as r
        from fastapi import HTTPException
        from unittest.mock import mock_open, patch
        import main
        with patch.object(r, "ensure_set", return_value="temp") as ensure, patch("builtins.open", mock_open(read_data=b"[]")):
            unknown = ["../file", "a" * 41]
            if len(main.app.routes) == 81:
                unknown.extend(["CaBles", "landing"])
            for name in unknown:
                with self.assertRaises(HTTPException) as error:
                    r.get_set(name)
                self.assertEqual(error.exception.status_code, 404)
            ensure.assert_not_called()
            data = r.get_set("sample")
            self.assertEqual((data.body, data.headers["Cache-Control"]), (b"[]", "max-age=600"))


class MonitoringAccessLayersTests(unittest.TestCase):
    def test_layers(self):
        from monitoring.access import layers as l
        from unittest.mock import patch
        import main
        with patch.object(l, "conf", return_value="mock-value"):
            body = l.get_layers()
            self.assertEqual(len(body["layers"]), 104 if len(main.app.routes) == 86 else 98)
            self.assertTrue(body["keys"])
            self.assertTrue(all(flag is True for flag in body["keys"].values()))
            self.assertEqual(body["key_for"], l.KEYS)


class MonitoringCamerasRoutesTests(unittest.TestCase):
    def test_routes(self):
        from monitoring.cameras import routes as r
        from fastapi import HTTPException
        from unittest.mock import patch
        base = "https" + "://example.test/image"
        with patch.dict(r.CAM_HOSTS, at=0, hosts=set()), patch.object(r.time, "time", return_value=10000), \
             patch.object(r, "read_set", return_value={"rows": [[0, 0, "", "", base]]}) as load, patch.object(r.requests, "get") as get:
            with self.assertRaises(HTTPException) as denied:
                r.get_cam("missing")
            self.assertEqual(denied.exception.status_code, 403)
            get.assert_not_called()
            get.return_value.status_code = 200
            get.return_value.raw.read.return_value = b"fixture"
            get.return_value.headers = {"content-type": "image/png"}
            result = r.get_cam(base)
            load.assert_called_once_with("cams")
            get.return_value.raw.read.assert_called_once_with(6000000, decode_content=True)
            self.assertEqual((result.body, result.headers["Cache-Control"]), (b"fixture", "no-store"))
            get.return_value.headers = {"content-type": "text/plain"}
            with self.assertRaises(HTTPException) as bad:
                r.get_cam(base)
            self.assertEqual(bad.exception.status_code, 502)


class MonitoringAccessTilesTests(unittest.TestCase):
    def test_tiles(self):
        from monitoring.access import tiles as t
        from fastapi import HTTPException
        from types import SimpleNamespace
        from unittest.mock import patch
        request = SimpleNamespace(headers={})
        with patch.object(t, "conf", return_value="dummy"), patch.object(t.TILE_HTTP, "get") as get, \
             patch.object(t, "TILE_MEM", {}), patch.object(t, "TILE_MAX", 1), patch.dict(t.ERRORS):
            for zoom, y, x in [(5, 0, 0), (6, 64, 0), (6, 0, -1)]:
                with self.assertRaises(HTTPException):
                    t.tile_vworld("Base", zoom, y, x, request)
            get.assert_not_called()
            get.return_value.status_code = 200
            get.return_value.headers = {"Content-Type": "image/png"}
            get.return_value.content = b"test"
            for x in [1, 1, 2, 1]:
                self.assertEqual(t.tile_vworld("Base", 6, 1, x, request).body, b"test")
            self.assertEqual(get.call_count, 3)
            self.assertEqual(len(t.TILE_MEM), 1)


class MonitoringAccessStaticTests(unittest.TestCase):
    def test_static(self):
        from monitoring.access.static import get_file
        from ui.assets import content
        from fastapi import HTTPException
        self.assertEqual(get_file("atlas.js").body, content("atlas_assets/atlas.js"))
        with self.assertRaises(HTTPException) as error:
            get_file("lab.js")
        self.assertEqual(error.exception.status_code, 404)


class MonitoringWeatherEventsTests(unittest.TestCase):
    def test_events(self):
        from monitoring.weather import events as e
        from unittest.mock import patch
        with patch.object(e, "fetch") as send, patch.object(e, "cached", side_effect=lambda k, t, make: make()):
            points = [{"type": "Point", "coordinates": [i, i + 1]} for i in (1, 3)]
            send.return_value.json.return_value = {"events": [{}, {"title": "A", "geometry": points + [{"type": "LineString"}],
                                                                "categories": [{"id": "test"}]}]}
            row, = e.live_eonet({})["rows"]
            self.assertEqual(row[:4], [3, 4, "A", "test"])


class MonitoringWeatherAlertsTests(unittest.TestCase):
    def test_alerts(self):
        from monitoring.weather import alerts as a
        from unittest.mock import patch
        xml = ('<items xmlns:g="http' + '://www.w3.org/2003/01/geo/wgs84_pos#">'
               '<item/><item><title>A</title><g:Point><g:lat>1</g:lat><g:long>2</g:long></g:Point>'
               '<pubDate>Thu, 01 Jan 2026 00:00:00 GMT</pubDate></item></items>')
        with patch.object(a, "fetch") as send, patch.object(a, "cached", side_effect=lambda k, t, make: make()):
            send.return_value.content = xml.encode()
            row, = a.live_gdacs({})["rows"]
            self.assertEqual(row[:5], [2, 1, "A", "", 1767225600])


class MonitoringWeatherFiresTests(unittest.TestCase):
    def test_fires(self):
        from monitoring.weather import fires as f
        from unittest.mock import patch
        with patch.object(f, "fetch") as send, patch.object(f, "cached", side_effect=lambda k, t, make: make()):
            send.return_value.text = "confidence,latitude,longitude,frp\nl,3,4,9\nh,1,2,3\nn,1.01,2.01,5.5\n"
            self.assertEqual(f.live_fires({})["rows"], [[2, 1, 5.5, 2]])


class MonitoringWeatherRadarTests(unittest.TestCase):
    def test_radar(self):
        from monitoring.weather import radar as r
        from unittest.mock import patch
        with patch.object(r, "fetch") as send, patch.object(r, "cached", side_effect=lambda k, t, make: make()):
            send.return_value.json.return_value = {"host": "site", "radar": {"past": [{}, {"path": "/latest", "time": 15}]}}
            self.assertEqual(r.live_radar({}), {"ts": 15, "tiles": "site/latest/256/{z}/{x}/{y}/2/1_1.png"})


class MonitoringLocationsOutagesTests(unittest.TestCase):
    def test_outages(self):
        from monitoring.locations import outages as o
        from unittest.mock import patch
        with patch.object(o, "fetch") as send, patch.object(o, "cached", side_effect=lambda k, t, make: make()), \
             patch.object(o, "read_set", return_value={"rows": [["XX", None, "Test", None, 1, 2]]}):
            send.return_value.json.return_value = {"data": [{}, {"entity": {"code": "XX"}, "event_cnt": 3, "scores": {"overall": 2.6}}]}
            self.assertEqual(o.live_outages({})["rows"], [[1, 2, "Test", "XX", 3, 3]])


class MonitoringSpaceOrbitsTests(unittest.TestCase):
    def test_orbits(self):
        from monitoring.space import orbits as o
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from unittest.mock import patch
        from fastapi import HTTPException
        import os
        with TemporaryDirectory() as temp, patch.object(o, "SET_DIR", temp), patch.dict(o.ERRORS), \
             patch.object(o, "fetch") as send, patch.object(o, "cached", side_effect=lambda k, t, make: make()):
            with self.assertRaises(HTTPException):
                o.live_sats({"group": "unknown"})
            send.return_value.text = "Example\n1 a\n2 b\nbad"
            one = o.live_sats({})
            self.assertEqual(one["tle"], [["Example", "1 a", "2 b"]])
            self.assertEqual(o.live_sats({}), one)
            send.assert_called_once()
            os.utime(Path(temp, "tle_stations.json"), (0, 0))
            send.return_value.text = ""
            self.assertEqual(o.live_sats({}), dict(one, old=True))


class MonitoringSpaceScheduleTests(unittest.TestCase):
    def test_schedule(self):
        from monitoring.space import schedule as s
        from unittest.mock import patch
        with patch.object(s, "fetch") as send, patch.object(s, "cached", side_effect=lambda k, t, make: make()):
            send.return_value.json.return_value = {"results": [{}, {"name": "Demo", "pad": {"latitude": 1, "longitude": 2},
                                                             "mission": {"description": "a" * 500}}]}
            row, = s.live_launches({})["rows"]
            self.assertEqual(row[:3], [2, 1, "Demo"])
            self.assertEqual(len(row[-1]), 300)


class MonitoringLocationsTravelTests(unittest.TestCase):
    def test_travel(self):
        from monitoring.locations import travel as t
        from unittest.mock import patch
        sample = {"rows": [["KR", "", "한국", "Republic of Korea"]]}
        with patch.object(t, "cached", side_effect=lambda key, ttl, call: call()), patch.object(t, "fetch") as send, \
             patch.object(t, "read_set", return_value=sample):
            send.return_value.content = b"<feed><item/><item><title>South Korea Travel Advisory - Level 2</title></item></feed>"
            level = t.live_advisories({})["KR"]
            self.assertEqual((level["name"], level["level"]), ("한국", 2))


class MonitoringLocationsGazetteerTests(unittest.TestCase):
    def test_gazetteer(self):
        from monitoring.locations import gazetteer as g
        from unittest.mock import patch
        cities = [[10, 20, "Example", "가상", None, 5, True], [11, 21, "Example Test", "가상도시", None, 1500000, False],
                  [12, 22, "Tiny", "작음", None, 5, False]]
        with patch.object(g, "cached", side_effect=lambda key, ttl, call: call()), \
             patch.object(g, "read_set", side_effect=[{"rows": []}, {"rows": cities}]):
            idx = g.gazetteer()
            self.assertEqual(idx["ko"]["가상"], (10, 20, "가상"))
            self.assertNotIn("Tiny", idx["en"])
            self.assertEqual(idx["re_en"].search("Example Test news").group(1), "Example Test")
            self.assertEqual(idx["re_ko"].search("가상도시 소식").group(1), "가상도시")


class MonitoringLocationsMatchTests(unittest.TestCase):
    def test_match(self):
        from monitoring.locations.match import locate
        import re
        index = {"en": {"A": (1, 1), "B": (1, 1), "C": (2, 2), "D": (3, 3)}, "re_en": re.compile("([A-D])")}
        self.assertEqual(locate("ABCD", "en", index), [(1, 1), (2, 2)])
        self.assertEqual(locate("", "en", index), [])


class MonitoringTopicsLocalTests(unittest.TestCase):
    def test_local(self):
        from monitoring.topics.local import news_items
        from news.service import NEWS
        from unittest.mock import patch
        with patch.object(NEWS, "get", side_effect=[[1], None, RuntimeError()]):
            self.assertEqual([news_items(), news_items(), news_items()], [[1], [], []])


class MonitoringTopicsMapTests(unittest.TestCase):
    def test_map(self):
        from monitoring.topics import map as m
        from unittest.mock import patch
        stories = [{"title": "Test", "src": "Source", "lang": "en", "ts": 7.8}]
        with patch.object(m, "gazetteer", return_value={}), patch.object(m, "news_items", return_value=stories), \
             patch.object(m, "locate", return_value=[(1, 2, "City")]), patch.object(m, "cached", side_effect=lambda k, t, fn: fn()):
            self.assertEqual(m.live_news({})["rows"], [[1, 2, "Test", "", 7, "", "City", "Source", "en"]])


class MonitoringTopicsTrendsTests(unittest.TestCase):
    def test_trends(self):
        from monitoring.topics import trends as t
        from unittest.mock import patch
        with patch.object(t, "cached", side_effect=lambda k, ttl, fn: fn()), patch.object(t, "fetch") as read:
            read.return_value.text = "<item><title><![CDATA[A &amp;amp; B]]></title><ht:approx_traffic>5</ht:approx_traffic></item>" * 21
            rows = t.trends("XX")
            self.assertEqual((len(rows), rows[0]["term"], rows[0]["traffic"]), (20, "A & B", "5"))


class MonitoringTopicsTrendMapTests(unittest.TestCase):
    def test_trend_map(self):
        from monitoring.topics import trend_map as t
        from unittest.mock import patch
        geo = {"rows": [["XX", "", "Test", "", 1, 2]]}
        with patch.object(t, "TREND_GEOS", ["XX"]), patch.object(t, "TRENDS", {"thread": None}), \
             patch.object(t, "MEM", {"trends:XX": (1000, [{"term": "A"}, {"term": "B"}])}), \
             patch.object(t, "read_set", return_value=geo), patch.object(t.time, "time", return_value=2000) as now, \
             patch.object(t.threading, "Thread") as thread:
            row, = t.live_trends({})["rows"]
            self.assertEqual(row[:6], [1, 2, "A", "Test", "XX", "B"])
            thread.assert_not_called()
            now.return_value = 3000
            for _ in range(2):
                self.assertTrue(t.live_trends({})["loading"])
            thread.return_value.start.assert_called_once()


class MonitoringTopicsWikiTests(unittest.TestCase):
    def test_wiki(self):
        from monitoring.topics import wiki as w
        from unittest.mock import patch
        with patch.object(w, "cached", side_effect=lambda k, ttl, fn: fn()), patch.object(w, "fetch") as read:
            read.return_value.json.return_value = {"items": [{"articles": [{"article": a} for a in ["Main_Page", "File:demo", "Example_One"]]}]}
            self.assertEqual(w.wiki_top("XX"), [{"title": "Example One", "project": "", "views": 0}])


class MonitoringTopicsSocialTests(unittest.TestCase):
    def test_social(self):
        from monitoring.topics import social as s
        from unittest.mock import patch, Mock
        post = Mock()
        post.json.return_value = [{"name": "example", "history": [{"uses": n} for n in (2, 3, 4)]}]
        with patch.object(s, "cached", side_effect=lambda k, ttl, fn: fn()), patch.object(s, "fetch", side_effect=[ValueError(), post]):
            out = s.live_social({})
            self.assertFalse(out["bluesky"])
            self.assertEqual(out["mastodon"][0]["uses"], 5)


class MonitoringLocationsIndicatorsTests(unittest.TestCase):
    def test_indicators(self):
        from monitoring.locations import indicators as i
        from unittest.mock import patch
        with patch.object(i, "WB_IND", [("a", "first", "%"), ("b", "other", "x")]), \
             patch.object(i, "cached", side_effect=lambda k, ttl, fn: fn()), patch.object(i, "fetch") as send:
            send.return_value.json.return_value = [{}, [{"indicator": {"id": "a"}, "value": 0, "date": "2024"},
                                                {"indicator": {"id": "b"}, "value": None}]]
            self.assertEqual(i.wb_country("XX"), [{"name": "first", "unit": "%", "value": 0, "year": "2024"}])


class MonitoringLocationsIndicatorMapTests(unittest.TestCase):
    def test_indicator_map(self):
        from monitoring.locations import indicator_map as i
        from fastapi import HTTPException
        from unittest.mock import patch
        with patch.object(i, "cached", side_effect=lambda k, ttl, fn: fn()), patch.object(i, "fetch") as send:
            with self.assertRaises(HTTPException):
                i.live_wb({"ind": "missing"})
            send.assert_not_called()
            send.return_value.json.return_value = [{}, [{"country": {"id": code}, "value": 1.234, "date": "2024"} for code in ["XX", "ALL"]]]
            self.assertEqual(i.live_wb({"ind": i.WB_IND[0][0]}), {"XX": {"v": 1.23, "y": "2024"}})


class MonitoringLocationsCountryTests(unittest.TestCase):
    def test_country(self):
        from monitoring.locations import country as c
        from fastapi import HTTPException
        from unittest.mock import patch
        data = {"countries": {"rows": [["XX", "", "이름", "Example", 1, 2, 3, None, "수도"]]}, "people": {"rows": []}}
        news = {"rows": [[0, 0, str(ts), None, ts, "", place, "test"] for ts, place in [(1, "수도"), (2, "이름"), (3, "다른 곳")]]}
        with patch.object(c, "read_set", side_effect=data.__getitem__), patch.object(c, "trends", side_effect=ValueError()), \
             patch.object(c, "wiki_top", return_value=[1]), patch.object(c, "live_advisories", return_value={"XX": 2}), \
             patch.object(c, "wb_country", return_value=[3]), patch.object(c, "live_news", return_value=news):
            with self.assertRaises(HTTPException):
                c.live_country({"iso": "zz"})
            data = c.live_country({"iso": "-xx"})
            self.assertEqual([item["ts"] for item in data["news"]], [2, 1])
            self.assertEqual((data["trends"], data["wiki"], data["advisory"], data["stats"]), ([], [1], 2, [3]))


class MonitoringTopicsSearchTests(unittest.TestCase):
    def test_search(self):
        from monitoring.topics import search as s
        from unittest.mock import patch
        with patch.object(s, "fetch") as send:
            send.return_value.text = ("<item><title>First - A+B</title><source>A+B</source></item>"
                "<item><title>A &amp; B</title><pubDate>Thu, 01 Jan 2026 00:00:00 GMT</pubDate></item>")
            rows = s.google_news("sample", "hl=en")
            self.assertEqual([item["title"] for item in rows], ["A & B", "First"])


class MonitoringTopicsPersonTests(unittest.TestCase):
    def test_person(self):
        from monitoring.topics import person as p
        from fastapi import HTTPException
        from unittest.mock import patch
        with patch.object(p, "news_items", return_value=[{"title": "Test", "ts": 5}, {"title": "기타"}]), \
             patch.object(p, "google_news", side_effect=[RuntimeError(), ["world"]]), patch.object(p, "cached", side_effect=lambda k, ttl, fn: fn()):
            with self.assertRaises(HTTPException):
                p.live_person({})
            result = p.live_person({"name": "예시", "en": "Test"})
            self.assertEqual((result["home"], result["world"]), ([], ["world"]))
            self.assertEqual([row["title"] for row in result["mine"]], ["Test"])


class MonitoringDatasetsListingsTests(unittest.TestCase):
    def test_listings(self):
        from monitoring.datasets import listings as l
        from unittest.mock import patch
        with patch.object(l, "read_set", return_value={"mmsi": {"1": "a"}, "imo": {"2": "b"}}) as read:
            self.assertEqual(l.ship_listed(1, 2), "a")
            self.assertEqual(l.ship_listed(0, 2), "b")
            read.side_effect = ValueError()
            self.assertIsNone(l.ship_listed(1, None))


class MonitoringAviationAuthTests(unittest.TestCase):
    def test_auth(self):
        from monitoring.aviation import auth as a
        from unittest.mock import patch
        with patch.object(a, "conf", return_value=None) as conf, patch.object(a, "cached", side_effect=lambda k, t, fn: fn()), \
             patch.object(a.requests, "post") as send:
            self.assertIsNone(a._token())
            send.assert_not_called()
            conf.return_value = "sample"
            send.return_value.json.return_value = {"access_token": "sample-result"}
            self.assertEqual(a._token(), "sample-result")
            send.side_effect = RuntimeError()
            self.assertIsNone(a._token())


class MonitoringAviationPacingTests(unittest.TestCase):
    def test_pacing(self):
        from monitoring.aviation import pacing as p
        from unittest.mock import patch
        with patch.dict(p.OPENSKY):
            self.assertEqual(p._pace(30, None), 900)
            for left, interval in [(None, 30), (2001, 30), (2000, 60), (800, 150), (200, 300)]:
                p.OPENSKY["left"] = left
                self.assertEqual(p._pace(30, True), interval)


class MonitoringAviationSourceTests(unittest.TestCase):
    def test_source(self):
        from monitoring.aviation import source as s
        from unittest.mock import patch
        with patch.object(s, "_token", return_value=None), patch.object(s, "fetch") as get, patch.dict(s.OPENSKY):
            get.return_value.headers = {}
            get.return_value.json.return_value = {"time": 10, "states": []}
            self.assertEqual(s._opensky(), ([], 10))


class MonitoringAviationOverviewTests(unittest.TestCase):
    def test_overview(self):
        from monitoring.aviation import overview as o
        from unittest.mock import patch
        with patch.object(o, "_token", return_value=None) as token, patch.object(o, "_opensky", return_value=([], 1)), \
             patch.object(o, "cached", side_effect=lambda k, t, fn: fn()), patch.object(o, "_pace", return_value=55):
            data = o.live_world({})
            self.assertEqual((data["source"], data["ts"], data["limit"], data["every"]), ("OpenSky", 1, 12, 55))
            token.return_value = "dummy"
            self.assertEqual(o.live_world({})["limit"], 30)


class MonitoringAviationRowsTests(unittest.TestCase):
    def test_rows(self):
        from monitoring.aviation import rows as r
        from unittest.mock import patch
        with patch.object(r, "sanctions", return_value={}):
            self.assertEqual(r._ac_rows([]), [])
        self.assertIsInstance(r.SANC_SEEN, dict)


class MonitoringAviationLayersTests(unittest.TestCase):
    def test_layers(self):
        from monitoring.aviation import layers
        from monitoring.aviation.overview import AC_COLS
        from atlas import LIVE
        self.assertIs(LIVE["flights"], layers.live_flights)
        self.assertIn(layers.live_mil, LIVE.values())
        self.assertIs(layers.AC_COLS, AC_COLS)


class MonitoringAviationHistoryTests(unittest.TestCase):
    def test_history(self):
        from monitoring.aviation import history as h
        from unittest.mock import patch
        with patch.object(h.requests, "get") as send:
            send.return_value.status_code = 200
            send.return_value.json.return_value = {"timestamp": 3, "trace": [[0, None], [2, 1, 2, 3]]}
            self.assertEqual(h._trace_day("sample", 0), [(5, 1, 2, 3, 0, "")])
            send.return_value.status_code = 404
            self.assertEqual(h._trace_day("sample", 1), [])


class MonitoringAviationAirportsTests(unittest.TestCase):
    def test_airports(self):
        from monitoring.aviation import airports as a
        from unittest.mock import patch
        airports = [[1.15, 2, "", "", "XYZ"], [1.01, 2, "", "", "ABC"]]
        with patch.object(a, "read_set", return_value={"rows": airports}), patch.object(a, "cached", side_effect=lambda k, t, fn: fn()):
            self.assertEqual(a._near_airport(1, 2), "ABC")
            self.assertEqual(a._near_airport(7, 6), "")


class MonitoringAviationLegsTests(unittest.TestCase):
    def test_legs(self):
        from monitoring.aviation import legs as l
        from fastapi import HTTPException
        from unittest.mock import patch
        with patch.object(l, "_trace_day", return_value=[]), patch.object(l, "cached", side_effect=lambda k, t, fn: fn()):
            self.assertEqual(l.past_legs("sample"), [])
        with patch.object(l, "past_legs", return_value=[{"start": 1, "end": 5, "path": [1]}]):
            with self.assertRaises(HTTPException):
                l.live_track({})
            self.assertEqual(l.live_track({"hex": "a", "time": 5}), {"track": [1]})
            self.assertEqual(l.live_track({"hex": "a", "time": 6}), {"track": []})


class MonitoringAviationDetailsTests(unittest.TestCase):
    def test_details(self):
        from monitoring.aviation import details as d
        from unittest.mock import patch
        with patch.object(d, "cached", return_value={"fixture": 1}) as memo:
            self.assertEqual(d.live_flight({}), {"fixture": 1})
            self.assertEqual(memo.call_count, 1)


class MonitoringAviationSummaryTests(unittest.TestCase):
    def test_summary(self):
        from monitoring.aviation import summary as s
        from unittest.mock import patch
        with patch.object(s, "live_world", return_value={"rows": [], "ts": 1, "every": 10}), \
             patch.object(s, "cached", side_effect=lambda k, t, fn: fn()), patch.object(s, "read_set", return_value={"rows": []}):
            data = s.live_hot_airports({})
            self.assertEqual((data["rows"], data["ts"], data["every"]), ([], 1, 60))


class MonitoringMaritimeTypesTests(unittest.TestCase):
    def test_types(self):
        from monitoring.maritime.types import ship_kind, SHIP_COLS
        self.assertEqual(len(SHIP_COLS), 11)
        for code, label in [(None, "기타"), ("30", "어선"), (60, "여객선"), (69, "여객선"), (70, "화물선"), (89, "유조선"), (90, "기타")]:
            self.assertEqual(ship_kind(code), label)


class MonitoringMaritimeRecordsTests(unittest.TestCase):
    def test_records(self):
        from monitoring.maritime import records as r
        from unittest.mock import patch
        import json
        with patch.dict(r.AIS, ships={}, count=0):
            r._ais_take("{}")
            self.assertEqual(r.AIS["count"], 0)
            with self.assertRaises(PermissionError):
                r._ais_take('{"error":"unavailable"}')
            r._ais_take(json.dumps({"MessageType": "ShipStaticData", "MetaData": {"MMSI": 1},
                                    "Message": {"ShipStaticData": {"Name": " Example "}}}))
            self.assertEqual(r.AIS["ships"][1]["name"], "Example")
            self.assertEqual(r.AIS["count"], 1)


class MonitoringMaritimeStreamTests(unittest.TestCase):
    def test_stream(self):
        from monitoring.maritime import stream as s
        from unittest.mock import patch
        with patch.dict(s.AIS, thread=1, seen=100, state="받는 중"), patch.object(s.time, "time", return_value=9999), \
             patch.object(s, "WebSocket") as ws:
            s._ais_run("dummy")
            self.assertIsNone(s.AIS["thread"])
            self.assertIn("쉬는 중", s.AIS["state"])
            ws.assert_not_called()


class MonitoringMaritimeFinlandTests(unittest.TestCase):
    def test_finland(self):
        from monitoring.maritime import finland as f
        from unittest.mock import patch
        item = {"geometry": {"coordinates": [1, 2]}, "mmsi": 1}
        with patch.object(f, "cached", return_value={1: ("Sample", 30, "Town")}), \
             patch.object(f, "fetch") as send, patch.object(f.time, "time", return_value=5000):
            send.return_value.json.return_value = {"features": [dict(item, properties={"timestampExternal": ts}) for ts in (5000000, 0)]}
            row, = f._finland_ships()
            self.assertEqual(row[4:10], ["Sample", 30, 1, "Town", 5000, "어선"])


class MonitoringMaritimeSupplementTests(unittest.TestCase):
    def test_supplement(self):
        from monitoring.maritime import supplement as s
        from unittest.mock import patch
        import main
        with patch.dict(s.MEM, clear=True), patch.object(s, "cached", return_value=[1]) as memo, \
             patch.dict(s.VF_GATE, at=10), patch.object(s.time, "time", return_value=11) as clock:
            self.assertEqual(s.web_ships([1, 2, 3, 4], 8), [])
            memo.assert_not_called()
            clock.return_value = 15
            self.assertEqual(s.web_ships([1, 2, 3, 4], 8), [1] if len(main.app.routes) == 86 else [])


class MonitoringMaritimeLayersTests(unittest.TestCase):
    def test_layers(self):
        from monitoring.maritime import layers as l
        from unittest.mock import patch
        import main
        row = [1, 2, 0, 0, "name", 0, 1, "", 0, "기타", ""]
        with patch.object(l, "conf", return_value=""), patch.dict(l.AIS, ships={}), patch.object(l, "cached", return_value=[row]), \
             patch.object(l, "web_ships", return_value=[row]) as web:
            data = l.live_ships({"w": 0, "s": 0, "e": 3, "n": 3})
            self.assertEqual(data["rows"], [row])
            self.assertEqual(web.call_count, int(len(main.app.routes) == 86))


class MonitoringMaritimeDetailsTests(unittest.TestCase):
    def test_details(self):
        from monitoring.maritime import details as d
        from unittest.mock import patch
        with patch.dict(d.AIS, ships={1: {"name": "Example", "trail": [10000, 20000, 3]}}), \
             patch.object(d, "ship_listed", return_value=None):
            self.assertEqual(d.live_ship({}), {"mmsi": 0})
            data = d.live_ship({"mmsi": 1})
            self.assertEqual((data["name"], data["trail"]), ("Example", [[1, 2]]))


class MonitoringMaritimeCatalogTests(unittest.TestCase):
    def test_catalog(self):
        from monitoring.maritime import catalog, records
        from atlas import LIVE
        self.assertIs(catalog.AIS, records.AIS)
        for handler in (catalog.live_sanctioned, catalog.live_dark):
            self.assertIn(handler, LIVE.values())


class MonitoringMaritimePortsTests(unittest.TestCase):
    def test_ports(self):
        from monitoring.maritime import ports as p
        from unittest.mock import patch
        ships = {n: {"lon": 1, "lat": 2, "t": 10, "sog": n} for n in range(5)}
        with patch.dict(p.AIS, ships=ships), patch.object(p, "read_set", return_value={"rows": [[1, 2, "Port", "XX"]]}), \
             patch.object(p.time, "time", return_value=20):
            self.assertEqual(p.live_hot_ports({})["rows"], [[1, 2, "Port", "XX", 5, 1]])
            ships.pop(1)
            self.assertFalse(p.live_hot_ports({})["rows"])


class MonitoringTopicsArticleTitlesTests(unittest.TestCase):
    def test_article_titles(self):
        from monitoring.topics.article_titles import _slug
        base = "https" + "://example.test/"
        self.assertEqual(_slug(base + "1234"), "example.test")
        self.assertEqual(_slug(base + "a-long-example-article.html"), "A long example article")


class MonitoringTopicsArchivesTests(unittest.TestCase):
    def test_archives(self):
        from monitoring.topics import archives as a
        from unittest.mock import patch
        import zipfile
        from io import BytesIO
        file = BytesIO()
        with zipfile.ZipFile(file, "w") as archive:
            archive.writestr("example.tsv", b"empty\trow\n")
        with patch.object(a, "fetch") as read, patch.dict(a.GD, events={}):
            read.return_value.content = file.getvalue()
            a._gd_file("example")
            self.assertEqual(a.GD["events"], {})


class MonitoringTopicsUpdatesTests(unittest.TestCase):
    def test_updates(self):
        from monitoring.topics import updates as u
        from unittest.mock import patch
        with patch.dict(u.GD, events={}, files=set(), thread=1, seen=0), patch.object(u.time, "time", return_value=10000), \
             patch.object(u.threading, "Thread") as worker:
            u._gd_run()
            self.assertIsNone(u.GD["thread"])
            self.assertEqual(u.live_conflict({})["rows"], [])
            self.assertTrue(u.live_conflict({})["loading"])
            worker.return_value.start.assert_called_once()


class MonitoringTopicsOptionalTests(unittest.TestCase):
    def test_optional(self):
        from monitoring.topics import optional as o
        from unittest.mock import patch
        with patch.object(o, "conf", return_value=None), patch.object(o, "fetch") as send:
            self.assertEqual(o.live_ucdp({})["rows"], [])
            send.assert_not_called()


class MonitoringLocationsOptionalTests(unittest.TestCase):
    def test_optional(self):
        from monitoring.locations import optional as o
        from unittest.mock import patch
        from atlas import LIVE
        import main
        with patch.object(o, "fetch") as send:
            for name in ("gpsjam", "frontline"):
                self.assertEqual(name in LIVE, len(main.app.routes) == 86)
            if len(main.app.routes) == 81:
                self.assertEqual(o.live_gpsjam({})["rows"], [])
                self.assertEqual(o.live_frontline({})["features"], [])
            send.assert_not_called()


class MonitoringRegistryTests(unittest.TestCase):
    def test_registry(self):
        from monitoring.registry import LIVE
        import atlas
        import main
        self.assertIs(LIVE, atlas.LIVE)
        self.assertTrue(all(callable(loader) for loader in LIVE.values()))
        self.assertTrue({"weather", "news", "kma_warn", "jp_jma", "kr_tide", "ioc_tide"} <= LIVE.keys())
        for name in ("gpsjam", "frontline", "jp_shake", "jp_eew"):
            self.assertEqual(name in LIVE, len(main.app.routes) == 86)


class MonitoringAccessLiveTests(unittest.TestCase):
    def test_live(self):
        from monitoring.access import live as a
        from fastapi import HTTPException
        from types import SimpleNamespace
        from unittest.mock import patch, Mock
        req = SimpleNamespace(query_params={"_by": "ignored", "term": "test"}, headers={})
        fetch = Mock(return_value={"ok": True})
        with patch.dict(a.LIVE, cams_kr=fetch), patch.dict(a.ERRORS, clear=True):
            a.get_live("cams_kr", req)
            fetch.assert_called_once_with({"term": "test"})
            req.headers["x-api-token"] = "fixture"
            a.get_live("cams_kr", req)
            fetch.assert_called_with({"term": "test", "_by": "cctv"})
            for name, failure, code in [("missing", None, 404), ("cams_kr", a.its_quota.QuotaStop("limit"), 503),
                                        ("cams_kr", RuntimeError("upstream"), 502)]:
                fetch.side_effect = failure
                with self.assertRaises(HTTPException) as result:
                    a.get_live(name, req)
                self.assertEqual(result.exception.status_code, code)


class MonitoringAccessStatusTests(unittest.TestCase):
    def test_status(self):
        from monitoring.access import status as s
        from unittest.mock import patch
        import json
        with patch.object(s, "conf", return_value="placeholder-value"), patch.object(s, "SETS", {"example": (None, 1)}), \
             patch.object(s, "set_path", return_value="nonexistent"), patch.object(s.its_quota, "status", return_value={}), \
             patch.object(s.kma_hub, "usage", return_value={"day": "sample", "unknown": "placeholder-value"}):
            result = s.get_status()
            self.assertEqual(result["sets"], {"example": "없음"})
            self.assertEqual(result["kma"], {"day": "sample"})
            self.assertNotIn("placeholder-value", json.dumps(result))


class MonitoringMountTests(unittest.TestCase):
    def test_mount(self):
        from atlas import router, LIVE
        from collections import Counter
        from monitoring.access.live import LIVE as bound
        from monitoring.datasets.storage import SETS
        import quake_alerts
        self.assertIs(LIVE, bound)
        self.assertIs(LIVE["jp_jma"], quake_alerts.LAYERS["jp_jma"])
        self.assertIn("countries", SETS)
        entries = Counter(r.path for r in router.routes)
        for name in ["live/{name}", "status", "layers", "its/usage", "set/{name}", "cam", "file/{name}", "keys"]:
            self.assertEqual(entries["/atlas/" + name], 1)


class MonitoringErrorPrivacyTests(unittest.TestCase):
    def test_error_privacy(self):
        from monitoring import cache as c
        from monitoring.access import live
        from monitoring.datasets import storage
        from monitoring.topics import updates
        from fastapi import HTTPException
        from types import SimpleNamespace
        from unittest.mock import Mock,patch
        from secrets import token_hex
        marker=token_hex(12)
        failure=RuntimeError("QuotaStop: "+marker)
        request=SimpleNamespace(query_params={},headers={})
        with patch.dict(c.ERRORS,clear=True),patch.dict(c.FAILED,clear=True),patch.dict(c.MEM,clear=True), \
             patch.dict(live.LIVE,sample=Mock(side_effect=failure)),patch.object(storage,"make_set",side_effect=failure):
            make=Mock(side_effect=failure)
            for _ in range(2):
                with self.assertRaises(RuntimeError):
                    c.cached("sample:test",30,make)
            make.assert_called_once()
            with self.assertRaises(HTTPException) as result:
                live.get_live("sample",request)
            self.assertEqual(result.exception.status_code,502)
            self.assertFalse(marker in result.exception.detail)
            storage._remake("sample")
            with patch.dict(updates.GD,seen=1000),patch.object(updates,"fetch",side_effect=failure),patch.object(updates,"time") as clock:
                clock.time.side_effect=[1000,2000]
                updates._gd_run()
            self.assertIn("conflict",c.ERRORS)
            self.assertFalse(marker in str(c.ERRORS) or marker in str(c.FAILED))
            limited=Mock(side_effect=live.its_quota.QuotaStop("sample limit"))
            live.LIVE["sample"]=lambda q:c.cached("limited",30,limited)
            for _ in range(2):
                with self.assertRaises(HTTPException) as result:
                    live.get_live("sample",request)
                self.assertEqual(result.exception.status_code,503)
                self.assertIn("sample limit",result.exception.detail)
            limited.assert_called_once()


class MonitoringTileErrorPrivacyTests(unittest.TestCase):
    def test_tile_error_privacy(self):
        from monitoring.access import tiles as m
        from unittest.mock import patch
        from types import SimpleNamespace
        from secrets import token_hex
        from urllib.parse import quote
        value=token_hex(5)+"/"+token_hex(4)
        encoded=quote(value,safe="")
        with patch.object(m,"conf",return_value=value),patch.object(m,"TILE_HTTP") as client,patch.dict(m.TILE_MEM,clear=True), \
             patch.dict(m.ERRORS,clear=True):
            client.get.return_value=SimpleNamespace(status_code=200,headers={"Content-Type":"application/xml"},
                                                    text="<ExceptionText>"+encoded+"</ExceptionText>")
            with self.assertRaises(m.HTTPException) as result:
                m.tile_vworld("Base",6,0,0,SimpleNamespace(headers={}))
            self.assertEqual(result.exception.status_code,404)
            self.assertIn("HTTP 200",m.ERRORS["vworld"])
            self.assertFalse(value in str(m.ERRORS) or encoded in str(m.ERRORS))


class MonitoringTrafficIncidentTimeTests(unittest.TestCase):
    def test_incident_time(self):
        from monitoring.traffic.incident_time import incident_stamp
        from datetime import datetime,timedelta,timezone
        self.assertEqual(incident_stamp("20240229103000.0"),datetime(2024,2,29,10,30,tzinfo=timezone(timedelta(hours=9))).timestamp())
        for bad in (None,"invalid","20260230103000"):
            self.assertEqual(incident_stamp(bad),0)


class MonitoringTrafficIncidentLifetimeTests(unittest.TestCase):
    def test_incident_lifetime(self):
        from monitoring.traffic.incident_lifetime import active_incident
        today=500*86400
        for accident,days in ((True,2),(False,365)):
            start=today-days*86400
            self.assertTrue(active_incident(accident,start,0,today))
            self.assertFalse(active_incident(accident,start-1,0,today))
            self.assertFalse(active_incident(accident,today-2,today-1,today))
            self.assertTrue(active_incident(accident,today-2,today,today))
        self.assertFalse(active_incident(True,0,today+1,today))


class MonitoringTrafficIncidentWordsTests(unittest.TestCase):
    def test_incident_words(self):
        from monitoring.traffic import incident_words as w
        for expr,text in [(w.RE_ACCIDENT_WORD,"차량 추돌"),(w.RE_ROAD_REQUEST,"포트홀"),(w.RE_ETC_CLOSED,"진입 금지"),(w.RE_ETC_WORK,"공사"),(w.RE_ETC_SERVICE,"휴게소")]:
            self.assertTrue(expr.search(text))
        self.assertFalse(w.RE_ACCIDENT_WORD.search("보수 요청"))


class MonitoringTrafficIncidentDetailTests(unittest.TestCase):
    def test_incident_detail(self):
        from monitoring.traffic.incident_detail import describe_incident
        self.assertIsNone(describe_incident({"message":"포트홀 보수"},True,"교통사고"))
        self.assertIsNone(describe_incident({"eventDetailType":"차량증가/정체"},False,"기타"))
        for text,label in [("터널 통제","차단"),("정비 작업","공사"),("주유소 점검","휴게소 안내"),("일반","기타")]:
            r=describe_incident({"message":text,"type":"국도","roadNo":"2","roadDrcType":"기점","lanesBlocked":"1차로"},False,"기타")
            self.assertEqual(r,("국도2호선",text,label,"기점 방향","1차로",""))


class MonitoringDatasetsLeadersTests(unittest.TestCase):
    def test_leaders(self):
        from monitoring.datasets.leaders import leader_rows
        from unittest.mock import patch,Mock
        land={"XX":["XX","","Example",0,10,20]}
        person={"iso":"XX","p":"example/Q1","en":"A"}
        query=Mock(side_effect=[[person,dict(person),{"p":"example/Q0","iso":"XX"}],[dict(person,ko="가")]])
        with patch("time.sleep") as sleep:
            rows=leader_rows(land,query)
            self.assertEqual([(r[0],r[2],r[3],r[-1]) for r in rows],[(10,"A","국가원수","Q1"),(10.35,"가","정부수반","Q1")])
            self.assertEqual(sleep.call_count,2)


class MonitoringDatasetsTermsTests(unittest.TestCase):
    def test_terms(self):
        from monitoring.datasets.terms import term_starts
        from unittest.mock import patch,Mock
        data=[{"iso":"X","start":"2025-01-02"},{"iso":"Y","start":"2023-01-02"},{"iso":"Y","start":"2022-01-02"}]
        query=Mock(side_effect=[data,[{"iso":"X","start":"2023-08-01"}]])
        with patch("time.sleep"):
            self.assertEqual(term_starts(query),{"X":"2023-08-01","Y":"2023-01-02"})


class MonitoringDatasetsAppointmentsTests(unittest.TestCase):
    def test_appointments(self):
        from monitoring.datasets.appointments import latest_appointments
        from unittest.mock import patch,Mock
        old={"iso":"XX","start":"2024-01-01"}
        new={"iso":"XX","start":"2025-01-01"}
        query=Mock(side_effect=[[old],ValueError("offline"),[new,old]])
        with patch("time.sleep"):
            self.assertEqual(latest_appointments("Q1",query),{"XX":new})
            self.assertEqual(query.call_count,3)


class MonitoringDatasetsCabinetTests(unittest.TestCase):
    def test_cabinet(self):
        from monitoring.datasets.cabinet import append_terms
        rows=[]
        land={"XX":["XX","","Example",0,10,20]}
        best={"XX":{"en":"A","p":"example/Q7","start":"2025-01-02T00:00:00"}}
        for starts in ({},{"XX":"2025-01-03"},{"XX":"2025-01-02"}):
            append_terms(rows,land,best,starts,"예시",0.7)
        self.assertEqual(rows,[[10.7,20,"A","예시","Example","XX","A","","Q7"]])


class MonitoringMaritimeStaticDataTests(unittest.TestCase):
    def test_static_data(self):
        from monitoring.maritime.static_data import apply_static
        ship={"name":"Sample"}
        apply_static(ship,{"Dimension":{"A":5,"B":10,"D":2},"CallSign":" EX ","Destination":" Test "})
        self.assertEqual((ship["name"],ship["length"],ship["beam"],ship["call"],ship["dest"]),("Sample",15,2,"EX","Test"))
        apply_static(ship,{"Name":" New ","MaximumStaticDraught":3})
        self.assertEqual((ship["name"],ship["draught"]),("New",3))


class MonitoringMaritimeSmallCraftTests(unittest.TestCase):
    def test_small_craft(self):
        from monitoring.maritime.small_craft import apply_report
        ship={}
        apply_report(ship,{"ReportB":{"ShipType":30,"CallSign":" X "}})
        apply_report(ship,{"ReportA":{"Name":" Sample "}})
        apply_report(ship,{"ReportA":{"Name":" "},"ReportB":{"CallSign":""}})
        self.assertEqual(ship,{"name":"Sample","call":"X","type":30})


class MonitoringMaritimeTrailTests(unittest.TestCase):
    def test_trail(self):
        from monitoring.maritime.trail import extend_trail
        ship={"lon":1,"lat":2,"sog":0}
        extend_trail(ship,100)
        self.assertNotIn("trail",ship)
        ship["sog"]=1
        extend_trail(ship,100)
        extend_trail(ship,219)
        self.assertEqual(list(ship["trail"]),[10000,20000,100])
        for i in range(1,46):
            extend_trail(ship,100+120*i)
        self.assertEqual(len(ship["trail"]),135)
        self.assertEqual(ship["trail"][2],220)


class MonitoringMaritimePositionTests(unittest.TestCase):
    def test_position(self):
        from monitoring.maritime.position import apply_position
        ship={}
        self.assertFalse(apply_position(ship,{"latitude":91,"longitude":1},{},"PositionReport"))
        self.assertEqual(ship,{})
        self.assertTrue(apply_position(ship,{"latitude":12.123456,"longitude":4,"ShipName":"X"},{"Name":" Other ","Cog":360,"Sog":100},"ExtendedClassBPositionReport"))
        self.assertEqual([ship[x] for x in ("name","lat","lon","sog","cog")],["Other",12.1235,4,99,0])


class MonitoringMaritimeCoordinatesTests(unittest.TestCase):
    def test_coordinates(self):
        from monitoring.maritime import records as m
        from unittest.mock import patch
        import json
        with patch.dict(m.AIS,ships={},count=0):
            def take(**point):
                m._ais_take(json.dumps({"MessageType":"PositionReport","MetaData":{"MMSI":1,**point}}))
            for invalid in (None,False,"?",200,[],float("nan")):
                take(latitude=1,longitude=invalid)
                take(latitude=invalid,longitude=1)
            take(latitude=1)
            self.assertEqual(m.AIS["count"],0)
            take(latitude=1,longitude=2)
            self.assertEqual((m.AIS["count"],m.AIS["ships"][1]["lon"]),(1,2))


class MonitoringAviationRouteDataTests(unittest.TestCase):
    def test_route_data(self):
        from monitoring.aviation import route_data as m
        from unittest.mock import patch,Mock
        def reply(**kwargs):
            res=Mock(status_code=200)
            res.json.return_value={"response":kwargs}
            return res
        plane=reply(aircraft={"manufacturer":"Example","type":"T","registered_owner":"excluded"})
        route=reply(flightroute={"airline":{"name":"A"},"origin":{"name":"B","other":"excluded"}})
        with patch.object(m.requests,"get",side_effect=[plane,route,OSError("offline")]) as get:
            data=m.route_data("123abc","X")
            self.assertEqual(data["plane"]["manufacturer"],"Example")
            self.assertEqual(data["route"]["from"]["name"],"B")
            self.assertNotIn("excluded",str(data))
            self.assertEqual(m.route_data("","X"),{})
            self.assertEqual(get.call_count,3)


class MonitoringAviationCurrentPathTests(unittest.TestCase):
    def test_current_path(self):
        from monitoring.aviation import current_path as m
        from unittest.mock import patch,Mock
        reply=Mock(status_code=200)
        reply.json.return_value={"path":[[1,2.123456,3.123456]]*601+[[2,None,2]]}
        with patch.object(m,"_token",return_value=""),patch.object(m.requests,"get",return_value=reply) as get:
            self.assertEqual(m.current_path("123abc"),[[3.1235,2.1235]]*600)
            self.assertNotIn("Authorization",get.call_args.kwargs["headers"])
            reply.status_code=503
            self.assertEqual(m.current_path("123abc"),[])


class MonitoringAviationPhotosTests(unittest.TestCase):
    def test_photos(self):
        from monitoring.aviation import photos as m
        from unittest.mock import patch,Mock
        reply=Mock(status_code=200)
        reply.json.return_value={"data":[{},{"image":"x","link":"y","photographer":"credit"}]}
        with patch.object(m.requests,"get",return_value=reply) as get:
            self.assertEqual(m.photo_list("123abc"),[{"img":"x","link":"y","by":"credit"}])
            self.assertEqual(get.call_args.kwargs["params"],{"m":"123ABC","n":6})
            reply.status_code=404
            self.assertEqual(m.photo_list("123abc"),[])


class MonitoringAviationRegistrationTests(unittest.TestCase):
    def test_registration(self):
        from monitoring.aviation import registration as m
        from unittest.mock import patch,Mock
        reply=Mock(status_code=200)
        reply.json.return_value={"Type":"T","Manufacturer":"M","RegisteredOwner":"excluded","OperatorFlagCode":"A"}
        with patch.object(m.requests,"get",return_value=reply):
            self.assertEqual(m.registration_details("123abc"),{"maker":"M","type":"T","code":None,"reg":None,"operator":"A"})
            reply.status_code=404
            self.assertFalse(any(m.registration_details("123abc").values()))


class MonitoringAviationLegSummariesTests(unittest.TestCase):
    def test_leg_summaries(self):
        from monitoring.aviation import leg_summaries as m
        from unittest.mock import patch
        legs=[{"start":1,"path":[[1,2]]},{"start":2}]
        with patch.object(m,"past_legs",return_value=legs) as query:
            self.assertEqual(m.leg_summaries("123abc"),{"flights":[{"start":1},{"start":2}]})
            query.assert_called_once_with("123abc")
            self.assertIn("path",legs[0])


class MonitoringAviationHistoryPointsTests(unittest.TestCase):
    def test_history_points(self):
        from monitoring.aviation.history_points import ordered_points
        self.assertEqual(ordered_points([[(2,"B"),(1.8,"skip")],[],[(1.1,"first"),(3,"C")]]),[(1.1,"first"),(2,"B"),(3,"C")])
        self.assertEqual(ordered_points([]),[])


class MonitoringAviationHistoryIntervalsTests(unittest.TestCase):
    def test_history_intervals(self):
        from monitoring.aviation.history_intervals import split_intervals
        a,b,c,d=[(t,1,2,3,flag) for t,flag in [(1,0),(1801,0),(3602,0),(3603,2)]]
        self.assertEqual(split_intervals([a,b,c,d]),[[a,b],[c],[d]])
        self.assertEqual(split_intervals([]),[])


class MonitoringAviationHistoryAltitudeTests(unittest.TestCase):
    def test_history_altitude(self):
        from monitoring.aviation.history_altitude import low
        for v,result in [("ground",True),(5999,True),(6000,False),("unknown",False),(None,False)]:
            self.assertEqual(low((0,0,0,v)),result)


class MonitoringAviationHistoryJoinTests(unittest.TestCase):
    def test_history_join(self):
        from monitoring.aviation.history_join import join_intervals
        a,b,c,d=[(n,1,2,alt,0,label) for n,alt,label in [(1,6500,"A"),(2,6500,"A"),(3,6500,"B"),(4,"ground","B")]]
        legs=[[a],[b],[c],[d]]
        self.assertEqual(join_intervals(legs),[[a,b],[c],[d]])
        self.assertEqual(legs,[[a],[b],[c],[d]])


class MonitoringAviationHistorySummaryTests(unittest.TestCase):
    def test_history_summary(self):
        from monitoring.aviation import history_summary as m
        from unittest.mock import patch
        legs=[[(k*1000+50*i,1,2,1200,0,"A") for i in range(8)] for k in range(32)]
        with patch.object(m,"_near_airport",return_value="ABC"),patch.object(m.time,"time",return_value=32000):
            self.assertEqual(m.summarize_intervals([legs[0][:4]]),[])
            data=m.summarize_intervals(legs)
            self.assertEqual(len(data),30)
            self.assertEqual((data[0]["start"],data[-1]["start"]),(31000,2000))
            self.assertEqual((data[0]["from"],data[0]["to"]),("ABC","ABC"))
