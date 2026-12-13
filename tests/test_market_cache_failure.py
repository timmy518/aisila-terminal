"""Only diagnostic categories and fixed guidance belong in cache state."""
import contextlib
import io
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from requests.exceptions import HTTPError, Timeout
from markets.cache import Cache
from markets.cache_failure import cache_failure


class CacheFailureTests(unittest.TestCase):
    def test_report_without_repeating_request(self):
        sample = "sample-request-marker"
        result = SimpleNamespace(status_code=429)
        load = Mock(side_effect=[42, HTTPError("request ?value=" + sample, response=result), 17])
        entry = Cache("test", load, 30)
        log = io.StringIO()
        with contextlib.redirect_stdout(log), patch("markets.cache.time.time") as clock:
            clock.return_value = 100
            self.assertEqual(entry.get(), 42)
            clock.return_value = 131
            self.assertEqual(entry.get(), 42)
            self.assertEqual(entry.stale(), {"error": "HTTP 429", "saved": 100})
            self.assertNotIn(sample, str((entry.error, entry.stale(), log.getvalue())))
            self.assertEqual(entry.get(), 42)
            self.assertEqual(load.call_count, 2)
            clock.return_value = 142
            self.assertEqual(entry.get(), 17)
            self.assertIsNone(entry.stale())

    def test_allow_only_fixed_text(self):
        self.assertEqual(cache_failure(RuntimeError("FRED 점검 중")), "FRED 점검 중")
        self.assertIn("시간 초과", cache_failure(Timeout("example")))
        for exc in (RuntimeError("FRED 점검 중 example"), ValueError("example"),
                    OSError("example"), HTTPError("example", response=SimpleNamespace(status_code="example"))):
            self.assertNotIn("example", cache_failure(exc))
