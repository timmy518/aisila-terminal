import unittest


class MacroFredTests(unittest.TestCase):
    def test_fred(self):
        from macro import fred
        from unittest.mock import patch
        import io, zipfile
        sample = "DATE,A,B\n2026-01-02,3,.\n2026-01-03,,5\n"
        expected = {"A": [("2026-01-02", 3.0)], "B": [("2026-01-03", 5.0)]}
        with patch.object(fred.requests, "get") as send:
            res = send.return_value
            res.content, res.text, res.headers = sample.encode(), sample, {}
            self.assertEqual(fred.fred_series(["A", "B"], "2026-01-01"), expected)
            self.assertIn("cosd=2026-01-01,2026-01-01", send.call_args.args[0])
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w") as z:
                z.writestr("sample.csv", sample)
            res.content = buf.getvalue()
            self.assertEqual(fred.fred_series(["A", "B"]), expected)
            res.content, res.text = b"<html>", "<html>Maintenance</html>"
            with self.assertRaises(fred.FredDown):
                fred.fred_series(["A"])


class MacroObservationsTests(unittest.TestCase):
    def test_observations(self):
        from macro.observations import _transform
        obs = [("2025-01-01", 100), ("2025-03-01", 125), ("2026-01-01", 150)]
        self.assertEqual(_transform(obs, "yoy"), [("2026-01-01", 50.0)])
        self.assertEqual(_transform(obs, "mom")[-1][1], 20)
        self.assertEqual(_transform(obs, "diff")[0][1], 25)
        self.assertEqual(_transform([], "mom"), [])
