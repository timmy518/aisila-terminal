import unittest


class RegionalCryptoPercentileTests(unittest.TestCase):
    def test_percentile(self):
        from regional.crypto.percentile import rank
        self.assertIsNone(rank(4, [None] + list(range(29))))
        self.assertEqual(rank(5, range(30)), 20)
        self.assertEqual(rank(5, range(30), invert=True), 80)


class RegionalCryptoDailyTests(unittest.TestCase):
    def test_daily(self):
        from regional.crypto import daily
        from unittest.mock import patch
        with patch.object(daily, "get") as query:
            query.return_value.json.return_value = [[0, 0, 0, 0, "4.5", 0, 0, "120"], []]
            self.assertEqual(daily.binance_daily("A"), [(4.5, 120)])


class RegionalCryptoSentimentTests(unittest.TestCase):
    def test_sentiment(self):
        from regional.crypto.sentiment import crypto_sentiment
        from regional.memo import MEMO
        from regional.http import HTTP
        from unittest.mock import patch, Mock
        def get(url, **options):
            if "klines" not in url:
                raise OSError()
            response = Mock()
            response.json.return_value = [[0, 0, 0, 0, 100, 0, 0, 1000]] * 200
            return response
        with patch.dict(MEMO, clear=True), patch.object(HTTP, "get", side_effect=get), patch("builtins.print"):
            parts = crypto_sentiment()
            self.assertEqual([r["score"] for r in parts], [100, 100, 0, 0])


class RegionalCryptoPricesTests(unittest.TestCase):
    def test_prices(self):
        from regional.crypto.prices import momentum, volume, volatility, year
        prices = [100] * 250
        self.assertEqual(momentum(prices), 100)
        self.assertEqual(volume(prices, [1] * 250), 100)
        self.assertEqual(volatility(prices), 0)
        self.assertEqual(year(list(range(400)))[0], 35)


class RegionalCryptoConcentrationTests(unittest.TestCase):
    def test_concentration(self):
        from regional.crypto import concentration as c
        from unittest.mock import patch
        with patch.object(c, "binance_daily", side_effect=[[(3, 1)] * n for n in (60, 62, 63, 65)]) as prices:
            self.assertEqual(c.crowding([5] * 120), 0)
            self.assertEqual(prices.call_count, 4)


class RegionalCryptoFundingScoreTests(unittest.TestCase):
    def test_funding_score(self):
        from regional.crypto import funding_score as f
        from unittest.mock import patch
        with patch.object(f, "get") as query:
            query.return_value.json.return_value = [{"fundingRate": n} for n in range(50)]
            self.assertEqual(f.funding(), 100)
            query.return_value.json.return_value.pop()
            self.assertIsNone(f.funding())


class RegionalCryptoImpliedTests(unittest.TestCase):
    def test_implied(self):
        from regional.crypto import implied as i
        from unittest.mock import patch
        with patch.object(i, "get") as query:
            query.return_value.json.return_value = {"result": {"data": [[0, 0, 0, 0, v] for v in range(40)]}}
            self.assertEqual(i.implied(), 0)


class RegionalCryptoStablecoinsTests(unittest.TestCase):
    def test_stablecoins(self):
        from regional.crypto import stablecoins as s
        from regional.memo import MEMO
        from unittest.mock import patch
        import time
        with patch.dict(MEMO, {"llama_stables": (time.time(), [(n, 1) for n in range(60)])}, clear=True), patch.object(s, "get") as query:
            self.assertEqual(s.stable(), 100)
            query.assert_not_called()


class RegionalCryptoGaugeTests(unittest.TestCase):
    def test_gauge(self):
        from regional.crypto import gauge as g
        from regional.memo import MEMO
        from unittest.mock import patch
        with patch.dict(MEMO, clear=True), patch.object(g.FEARGREED, "get", return_value={"crypto": {"score": 38}}), \
             patch.object(g, "crypto_sentiment", side_effect=RuntimeError), patch("builtins.print"):
            row = g.crypto_gauge({})["groups"][0]
            self.assertEqual((row["score"], row["parts"], row["foot"]), (38, [], ""))
