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


class RegionalMemoTests(unittest.TestCase):
    def test_memo(self):
        from regional import memo as m
        from unittest.mock import patch, Mock
        load = Mock(side_effect=[7, RuntimeError(), RuntimeError()])
        with patch.dict(m.MEMO, clear=True), patch.object(m.time, "time", return_value=5) as now:
            self.assertEqual(m.memo("sample", 10, load), 7)
            now.return_value = 14
            self.assertEqual(m.memo("sample", 10, load), 7)
            load.assert_called_once()
            now.return_value = 15
            self.assertEqual(m.memo("sample", 10, load), 7)
            with self.assertRaises(RuntimeError):
                m.memo("other", 10, load)
