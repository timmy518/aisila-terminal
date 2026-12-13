import unittest


class MarketsHttpTests(unittest.TestCase):
    def test_http(self):
        from markets.http import HEADERS, SESSION
        self.assertEqual(SESSION.headers["Accept"], HEADERS["Accept"])
        self.assertEqual(next(iter(SESSION.adapters.values())).max_retries.total, 1)


class MarketsSettingsTests(unittest.TestCase):
    def test_settings(self):
        from pathlib import Path
        import tempfile
        from unittest.mock import patch
        from markets import settings
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "test.json"
            with patch.object(settings, "SETTINGS_FILE", path):
                self.assertEqual(settings.settings(), {})
                self.assertEqual(settings.settings(), settings.SETTINGS_TEMPLATE)
                path.write_text("{}", encoding="utf-8")
                self.assertEqual(settings.settings(), {})
