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
