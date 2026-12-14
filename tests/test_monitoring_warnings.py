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


class WarningFeedTests(unittest.TestCase):
    def test_fallback_and_active_warning_rows(self):
        from unittest.mock import patch
        from monitoring import warnings as w

        content = "\n".join([
            "# REG_KO,TM_FC,TM_EF,WRN,LVL,CMD",
            "서울,202612120100,202612120200,R,1,1",
            "서울,202612120100,202612120200,W,2,3",
            "서울,202612120100,202612120200,R,2,해제",
            "서울,202612120100,202612120200,W,2,2",
            "없음,202612120100,202612120200,W,2,3",
        ])
        with patch.object(w, "cached", side_effect=lambda key, ttl, fn: fn()), \
                patch.object(w, "conf", return_value="example"), \
                patch.object(w, "wrn_place", side_effect=lambda area: (1., 2.) if area == "서울" else None), \
                patch.object(w.kma_hub, "hub_text", side_effect=["<HTML>", content]) as feed:
            result = w.live_kma_warn({})
        self.assertEqual(feed.call_count, 2)
        self.assertEqual([c.args[2] for c in feed.call_args_list], ["warn", "warn"])
        self.assertEqual(result["path"], w.KMA_PATHS[1][0])
        self.assertEqual(result["unplaced"], 1)
        self.assertEqual([r[:3] for r in result["rows"]], [[1., 2., "서울 호우주의보"], [1.04, 2.02, "서울 강풍경보"]])
        self.assertEqual(result["rows"][1][-1], "연장")
        self.assertEqual(result["rows"][0][7] - result["rows"][0][6], 3600)

    def test_raw_bound_and_failed_alternatives(self):
        from unittest.mock import patch
        from monitoring import warnings as w
        with patch.object(w, "conf", return_value="example"), \
                patch.object(w.kma_hub, "hub_text", side_effect=["a" * 4010, RuntimeError("first"), RuntimeError("last")]):
            self.assertEqual(w.live_kma_warn({"raw": "1"})["raw"], "a" * 4000)
            with self.assertRaisesRegex(RuntimeError, "last"):
                w.live_kma_warn({"raw": "1"})


class WarningDisplayTests(unittest.TestCase):
    def test_parent_area_and_unrecognized_names(self):
        from monitoring.warning_display import warning_rows
        locate = {"parent": (1., 2.)}.get
        records = [
            {"REG_KO": "child", "REG_UP_KO": "parent", "WRN": "기타", "LVL": "예비", "CMD": "발표"},
            {"REG_KO": "parent", "WRN": "강풍", "LVL": "주의", "CMD": "해제"},
            {"REG_KO": "parent", "CMD": "3"},
            {"REG_KO": "unknown"},
        ]
        rows, missing = warning_rows(records, locate)
        self.assertEqual(missing, 1)
        self.assertEqual(rows, [
            [1., 2., "child 기타예비특보", "기타", "예비특보", "child", 0, 0, "발표"],
            [1.04, 2.02, "parent 특보", "특보", "", "parent", 0, 0, "연장"],
        ])
        self.assertEqual(warning_rows([], locate), ([], 0))
