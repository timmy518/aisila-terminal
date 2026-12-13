import unittest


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
