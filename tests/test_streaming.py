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


class StreamingFinnhubFilterTests(unittest.TestCase):
    def test_finnhub_filter(self):
        from streaming import finnhub_filter as f
        from unittest.mock import patch
        with patch.dict(f.FH_RECENT, clear=True):
            for _ in range(5):
                self.assertTrue(f._fh_ok("A", 100))
            self.assertFalse(f._fh_ok("A", 110))
            for _ in range(20):
                f._fh_ok("A", 110)
            self.assertTrue(f._fh_ok("A", 110))
            self.assertEqual(len(f.FH_RECENT["A"]), 15)


class StreamingFinnhubSymbolsTests(unittest.TestCase):
    def test_finnhub_symbols(self):
        from streaming import finnhub_symbols as f
        from unittest.mock import patch
        wanted = {"ZZ" + chr(65 + i): 900 + i for i in range(25)}
        with patch.dict(f.FH, want=wanted), patch.object(f.time, "time", return_value=1000):
            selected = f._fh_wanted()
            self.assertTrue(set(f.TAPE_STOCKS).issubset(selected))
            self.assertEqual(len(selected), 50)
            self.assertIn("ZZY", selected)
            self.assertNotIn("ZZA", selected)
