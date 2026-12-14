import unittest


class MarketsTapeSymbolsTests(unittest.TestCase):
    def test_tape_symbols(self):
        from markets.tape_symbols import TAPE_STOCKS, TAPE_STOCKS_KR
        self.assertEqual(len({s[:6] for s in TAPE_STOCKS_KR}), 40)
        self.assertTrue(all(s[:6].isdigit() for s in TAPE_STOCKS_KR))
        self.assertIn("AAPL", TAPE_STOCKS)
        self.assertTrue(all(TAPE_STOCKS.values()))


class MarketsTapeGoogleTests(unittest.TestCase):
    def test_tape_google(self):
        from markets import tape_google as provider
        from unittest.mock import patch
        import json
        with patch.object(provider.SESSION, "post") as post:
            post.return_value.text = json.dumps([[None, None, json.dumps([[]])]])
            try:
                rows = provider._tape_google()
            except RuntimeError as error:
                self.assertIn("부족", str(error))
                post.assert_called_once()
            else:
                self.assertEqual(rows, [])
                post.assert_not_called()


class MarketsTapeYahooTests(unittest.TestCase):
    def test_tape_yahoo(self):
        from markets import tape_yahoo as provider
        from unittest.mock import patch
        data = {"AAA": {"close": [4, None], "chartPreviousClose": 3}, "BBB": {}}
        with patch.object(provider, "yahoo_spark", return_value=data):
            self.assertEqual(provider._tape_yahoo(), [{"sym": "AAA", "price": 4, "prev": 3, "ext": None}])


class MarketsTapeUsTests(unittest.TestCase):
    def test_tape_us(self):
        from markets import tape_us as tape
        from unittest.mock import patch
        live = "google_retry_at" in tape.TAPE_STATE
        with patch.dict(tape.TAPE_STATE), patch.object(tape, "_tape_google", side_effect=ValueError("test")) as first, \
             patch.object(tape, "_tape_yahoo", return_value=[{}]), patch("builtins.print"):
            for _ in range(2):
                self.assertEqual(tape.load_tape()["source"], "yahoo")
            self.assertEqual(first.call_count, int(live))
            self.assertEqual(tape.TAPE.ttl(), 15)


class MarketsTapeKrTests(unittest.TestCase):
    def test_tape_kr(self):
        from markets import tape_kr as tape
        from unittest.mock import patch
        symbol = next(iter(tape.TAPE_STOCKS_KR))
        data = [{"itemCode": symbol[:6], "closePriceRaw": "83", "compareToPreviousClosePriceRaw": "-4", "localTradedAt": "2000-01-03"}, {"itemCode": "other", "closePriceRaw": 2}]
        with patch.object(tape.SESSION, "get") as get:
            get.return_value.json.return_value = {"datas": data}
            ret = tape.load_tape_kr()
            self.assertFalse(ret["open_today"])
            self.assertEqual(ret["rows"], [{"sym": symbol, "price": 83, "prev": 87}])


class MarketsInstrumentsTests(unittest.TestCase):
    def test_instruments(self):
        from markets.instruments import RE_KR_TICKER, RE_US_TICKER
        self.assertTrue(RE_US_TICKER.fullmatch("BRK-B"))
        self.assertIsNone(RE_US_TICKER.fullmatch("BRK.B"))
        self.assertTrue(RE_KR_TICKER.fullmatch("005930.KS"))
        self.assertIsNone(RE_KR_TICKER.fullmatch("12345.KQ"))
