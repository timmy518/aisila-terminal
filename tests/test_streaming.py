import unittest


class StreamingTradesTests(unittest.TestCase):
    def test_trades(self):
        import toss
        from streaming import trades as t
        from markets.heatmap import MAP
        from unittest.mock import patch
        with patch.dict(t.FH, seq=0, want={"TESTX": 850, "OLDXX": 600}, trades=[], kr_tape=990), \
             patch.object(t.time, "time", return_value=1000), patch.object(MAP, "data", [{"sym": "THIRD", "w": 4}]), \
             patch.dict(toss.KR_ROUTE, map=set(), watch=set()):
            self.assertIn("TESTX", t._watched())
            self.assertNotIn("OLDXX", t._watched())
            self.assertIn("005930.KS", t._watched())
            toss._send_kr([("005930.KS", 7, 10, 1, "t")])
            t._emit([("A", 10, 20, 2, "f")])
            self.assertEqual([row[0] for row in t.FH["trades"]], [1, 2])
            self.assertEqual(toss.us_priority(["THIRD", "AAPL", "FIRST"]), ["FIRST", "AAPL", "THIRD"])
