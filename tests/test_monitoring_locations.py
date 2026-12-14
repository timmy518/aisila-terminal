import unittest

from edition import PUBLIC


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


class MonitoringLocationsOutagesTests(unittest.TestCase):
    def test_outages(self):
        from monitoring.locations import outages as o
        from unittest.mock import patch
        with patch.object(o, "fetch") as send, patch.object(o, "cached", side_effect=lambda k, t, make: make()), \
             patch.object(o, "read_set", return_value={"rows": [["XX", None, "Test", None, 1, 2]]}):
            send.return_value.json.return_value = {"data": [{}, {"entity": {"code": "XX"}, "event_cnt": 3, "scores": {"overall": 2.6}}]}
            self.assertEqual(o.live_outages({})["rows"], [[1, 2, "Test", "XX", 3, 3]])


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


class MonitoringLocationsOptionalTests(unittest.TestCase):
    def test_optional(self):
        from monitoring.locations import optional as o
        from unittest.mock import patch
        from atlas import LIVE
        with patch.object(o, "fetch") as send:
            for name in ("gpsjam", "frontline"):
                self.assertEqual(name in LIVE, not PUBLIC)
            if PUBLIC:
                self.assertEqual(o.live_gpsjam({})["rows"], [])
                self.assertEqual(o.live_frontline({})["features"], [])
            send.assert_not_called()


class OptionalMapDataTests(unittest.TestCase):
    def test_geometry_rounding_and_empty_collections(self):
        from edition import PUBLIC
        from unittest.mock import Mock, patch
        from monitoring.datasets import cables
        from monitoring.locations import optional
        shape = {"type": "Polygon", "coordinates": [[[0.1234, 0.5678], [1., 1.]]]}
        items = [{"geometry": shape, "properties": {"name": "sample"}}]
        response = Mock()
        response.json.return_value = {"features": items}
        with patch.object(cables, "fetch", return_value=response) as reader:
            first = cables.build_cables()["features"]
            self.assertEqual(reader.call_count, int(not PUBLIC))
        response.json.return_value = {"map": {"features": items}, "id": "example"}
        manifest, empty = Mock(text="example\n"), Mock(text="hex\n")
        with patch.object(optional, "cached", side_effect=lambda name, seconds, fn: fn()), \
                patch.object(optional, "fetch", side_effect=[response, manifest, empty]) as reader:
            second = optional.live_frontline({})["features"]
            self.assertEqual(optional.live_gpsjam({})["rows"], [])
            self.assertEqual(reader.call_count, 0 if PUBLIC else 3)
        if PUBLIC:
            self.assertEqual([first, second], [[], []])
        else:
            self.assertEqual(first[0]["geometry"]["coordinates"][0][0], [0.12, 0.57])
            self.assertEqual(second[0]["geometry"]["coordinates"][0][0], [0.123, 0.568])
