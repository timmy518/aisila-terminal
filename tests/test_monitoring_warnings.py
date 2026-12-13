import unittest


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
