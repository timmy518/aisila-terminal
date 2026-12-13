import unittest


class RegionalHttpTests(unittest.TestCase):
    def test_http(self):
        from regional import http
        from unittest.mock import patch
        with patch.object(http.HTTP, "get") as send:
            result = http.get("sample", params={"n": 1})
            send.assert_called_once_with("sample", timeout=12, params={"n": 1})
            result.raise_for_status.assert_called_once_with()
            result.raise_for_status.side_effect = ValueError()
            with self.assertRaises(ValueError):
                http.get("missing")
