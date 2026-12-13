import unittest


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
