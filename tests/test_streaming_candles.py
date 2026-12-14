import unittest


class StreamingDelayTests(unittest.TestCase):
    def test_delay(self):
        from streaming.delay import _yahoo_delay
        meta = {"instrumentType": "FUTURE", "regularMarketTime": 700,
                "currentTradingPeriod": {"pre": {"start": 1}, "post": {"end": 1100}}}
        self.assertEqual(_yahoo_delay(meta, 1000), (5, True))
        self.assertEqual(_yahoo_delay(meta, 1200), (10, False))
        self.assertEqual(_yahoo_delay(dict(meta, symbol="^KS11"), 1000), (0, True))
        self.assertEqual(_yahoo_delay({}, 1000), (15, False))


class StreamingOhlcTests(unittest.TestCase):
    def test_ohlc(self):
        from streaming.ohlc import candle_rows
        q = {"open": [1, 2], "high": [2, None], "low": [1, 1], "close": [2, 2]}
        self.assertEqual(candle_rows({"timestamp": [1, 2], "indicators": {"quote": [q]}}), [[1, 1, 2, 1, 2, 0]])
        self.assertEqual(candle_rows({}), [])


class StreamingAggregateTests(unittest.TestCase):
    def test_aggregate(self):
        from streaming.aggregate import four_hour_bars
        rows = [[120, 3, 4, 2, 3, 10], [14399, 3, 6, 1, 5, 12], [14400, 5, 7, 4, 6, 2]]
        self.assertEqual(four_hour_bars(rows), [[0, 3, 6, 1, 5, 22], [14400, 5, 7, 4, 6, 2]])
        self.assertEqual(rows[0][0], 120)


class StreamingCandlesTests(unittest.TestCase):
    def test_candles(self):
        from streaming import candles as c
        from unittest.mock import patch
        from fastapi import HTTPException
        q = {k: [2] for k in ["open", "high", "low", "close"]}
        bar = {"meta": {"shortName": "A  B"}, "timestamp": [1], "indicators": {"quote": [q]}}
        with patch.dict(c.CANDLES, clear=True), patch.object(c.SESSION, "get") as get:
            res = get.return_value
            res.status_code = 200
            res.json.side_effect = [{"chart": {"result": [{"meta": {}}]}}, {"chart": {"result": [bar]}}]
            data = c.get_candles("abc", "240")
            self.assertEqual((data["sym"], data["tf"], data["name"]), ("ABC", "D", "A B"))
            self.assertEqual(c.get_candles("ABC", "D"), data)
            self.assertEqual(get.call_count, 2)
            for sym, tf in [("bad/sym", "D"), ("ABC", "invalid")]:
                with self.assertRaises(HTTPException):
                    c.get_candles(sym, tf)
