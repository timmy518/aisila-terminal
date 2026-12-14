import unittest

from edition import PUBLIC


class StreamingTradesTests(unittest.TestCase):
    def test_trades(self):
        from broker import kr_delivery as delivery
        from broker.us_order import us_priority
        from streaming import trades as t
        from markets.heatmap import MAP
        from unittest.mock import patch
        with patch.dict(t.FH, seq=0, want={"TESTX": 850, "OLDXX": 600}, trades=[], kr_tape=990), \
             patch.object(t.time, "time", return_value=1000), patch.object(MAP, "data", [{"sym": "THIRD", "w": 4}]), \
             patch.dict(delivery.KR_ROUTE, map=set(), watch=set()):
            self.assertIn("TESTX", t._watched())
            self.assertNotIn("OLDXX", t._watched())
            self.assertIn("005930.KS", t._watched())
            delivery._send_kr([("005930.KS", 7, 10, 1, "t")])
            t._emit([("A", 10, 20, 2, "f")])
            self.assertEqual([row[0] for row in t.FH["trades"]], [1, 2])
            self.assertEqual(us_priority(["THIRD", "AAPL", "FIRST"]), ["FIRST", "AAPL", "THIRD"])


class StreamingGoogleTests(unittest.TestCase):
    def test_google(self):
        from streaming import google as g
        from unittest.mock import patch
        state = {"last": {}}
        with patch.object(g, "_watched", return_value=["^GSPC"]), patch.object(g, "_g_quotes", return_value=[(g.G_IDS["^GSPC"], 3, 9)]) as query:
            data = g._google_once(state)
            if not PUBLIC:
                self.assertEqual(data, [("^GSPC", 3, 9000, 0, "g")])
            else:
                self.assertFalse(data)
                query.assert_not_called()
            self.assertEqual(g._google_once(state), [])


class StreamingNaverTests(unittest.TestCase):
    def test_naver(self):
        from streaming import naver as n
        from unittest.mock import patch
        state, item = {"last": {}}, {"itemCode": "123456", "closePriceRaw": 5, "accumulatedTradingVolumeRaw": 100}
        with patch.object(n, "_watched", return_value=["123456.KS"]), patch.object(n.SESSION, "get") as send:
            send.return_value.json.return_value = {"datas": [item]}
            self.assertEqual(n._naver_once(state)[0][3], 0)
            self.assertEqual(n._naver_once(state), [])
            item["accumulatedTradingVolumeRaw"] = 105
            self.assertEqual(n._naver_once(state)[0][3], 5)
            item["accumulatedTradingVolumeRaw"] = 1
            self.assertEqual(n._naver_once(state)[0][3], 0)


class StreamingPollingTests(unittest.TestCase):
    def test_polling(self):
        from streaming import polling as p
        from unittest.mock import patch
        self.assertEqual("google" in p.POLLERS, not PUBLIC)
        for val, expected in [(0, 0), (0.4, 1), ("invalid", 2), (4, 4)]:
            with patch.object(p, "settings", return_value={"gap": val}):
                self.assertEqual(p._poll_gap("gap"), expected)
        with patch.dict(p.FH, seen=0), patch.dict(p.POLL["naver"], thread="old", state="받는 중"):
            p._poll_run("naver", *p.POLLERS["naver"])
            self.assertIsNone(p.POLL["naver"]["thread"])


class StreamingRoutesTests(unittest.TestCase):
    def test_routes(self):
        from streaming import routes as r
        from unittest.mock import patch
        rows = [(1, "X", 2, 100, 1, "f"), (2, "A", 3, 200, 4, "f")]
        with patch.dict(r.FH, want={}, seq=2, trades=rows, waiting=0), patch.dict("streaming.subscriptions.POLLERS", clear=True), \
             patch.object(r, "_fh_key", return_value=""), patch.object(r.time, "sleep"):
            out = r.get_trades(after=1, syms="A,123456.KS,***")
            self.assertEqual(out["rows"], [list(rows[-1][1:])])
            self.assertEqual(out["seq"], 2)
            self.assertEqual(set(r.FH["want"]), {"A", "123456.KS"})
            self.assertEqual(r.FH["waiting"], 0)


class StreamingStatusTests(unittest.TestCase):
    def test_status(self):
        from streaming import status as s
        from unittest.mock import patch
        with patch.dict(s.FH, seen=920, seq=13, count=14), patch.dict(s.FH_CODES, {str(i): i for i in range(20)}, clear=True), \
             patch.object(s, "_fh_wanted", return_value=["A"]), patch.object(s.secret_vault, "has_secret", return_value=False):
            data = s.stream_status(1000)["실시간시세"]
            self.assertEqual(data["last_request_sec"], 80)
            self.assertEqual(data["queued"], 13)
            self.assertEqual(list(data["finnhub"]["codes"]), [str(i) for i in range(19, 7, -1)])
            self.assertEqual(set(data["naver"]), {"state", "count", "polls", "fails"})


class OptionalSourcePolicyTests(unittest.TestCase):
    def test_auxiliary_quotes_follow_edition_policy(self):
        import json
        from unittest.mock import Mock, patch
        from edition import PUBLIC
        from streaming import google
        pair = ("XYZ", "TEST")
        item = [None] * 19
        item[1], item[5], item[11], item[16], item[17], item[18] = list(pair), [5], [30], [7], [20], [25]
        result = Mock()
        result.text = "prefix\n" + json.dumps([["ignored", "", json.dumps([[[], [item]]])]])
        with patch.object(google.SESSION, "post", return_value=result) as post:
            quotes = google._g_quotes([pair])
            if PUBLIC:
                self.assertEqual(quotes, [])
                post.assert_not_called()
            else:
                self.assertEqual(quotes, [(pair, 7, 25)])
                post.assert_called_once()
                item[18] = [19]
                result.text = json.dumps([["ignored", "", json.dumps([[[item]]])]])
                self.assertEqual(google._g_quotes([pair]), [(pair, 5, 20)])
