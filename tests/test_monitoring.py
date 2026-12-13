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
