import unittest

from edition import PUBLIC


class RegionalCryptoSymbolsTests(unittest.TestCase):
    def test_symbols(self):
        from regional.crypto.symbols import COINS, SECTORS
        self.assertEqual(len(dict(COINS)), len(COINS))
        self.assertEqual(len(dict(SECTORS)), len(SECTORS))
        self.assertEqual(dict(COINS)["bitcoin"], "비트코인")
        self.assertIn("layer-1", dict(SECTORS))


class RegionalCryptoSummaryTests(unittest.TestCase):
    def test_summary(self):
        from regional.crypto.summary import crypto_cards
        from regional.memo import MEMO
        import time
        from unittest.mock import patch
        data = {"total_market_cap": {"usd": 1e12}, "market_cap_percentage": {"btc": 50, "eth": 20},
                "total_volume": {"usd": 1e10}}
        points = [(n, n * 1e9) for n in range(1, 41)]
        with patch.dict(MEMO, {"gecko_global": (time.time(), data), "llama_stables": (time.time(), points),
                               "llama_tvl": (time.time(), points)}, clear=True):
            rows = crypto_cards({})["items"]
            self.assertEqual(len(rows), 5)
            self.assertEqual(rows[0]["value"], "1.00조 달러")
            self.assertEqual(rows[-1]["dir"], 1)


class RegionalCryptoMarketCapTests(unittest.TestCase):
    def test_market_cap(self):
        from regional.crypto import market_cap as c
        from regional.memo import MEMO
        from unittest.mock import patch
        with patch.dict(MEMO, clear=True), patch.object(c, "get") as query:
            query.return_value.json.return_value = {"data": {"total_market_cap": {"usd": 1e12}, "total_volume": {"usd": 1e10},
                "market_cap_percentage": {"btc": 50, "eth": 21}, "market_cap_change_percentage_24h_usd": -4}}
            rows = c.market()
            self.assertEqual((rows[0]["dir"], rows[1]["value"]), (-1, "50.0%"))


class RegionalCryptoFlowsTests(unittest.TestCase):
    def test_flows(self):
        from regional.crypto import flows
        from regional.memo import MEMO
        from unittest.mock import patch
        with patch.dict(MEMO, clear=True), patch.object(flows, "get") as query:
            query.return_value.json.return_value = [{"date": i + 1, "tvl": (31 - i) * 1e9} for i in range(31)]
            row = flows.flow("test", "test", "test", lambda d: d["tvl"], "test")[0]
            self.assertEqual((row["dir"], row["spark"][-1], len(row["spark"])), (-1, 1, 11))


class RegionalCryptoPerformanceTests(unittest.TestCase):
    def test_performance(self):
        from regional.crypto import performance as p
        from regional.memo import MEMO
        from unittest.mock import patch
        with patch.dict(MEMO, clear=True), patch.object(p, "get") as query:
            query.return_value.json.return_value = [{"id": "bitcoin", "symbol": "btc", "price_change_percentage_7d_in_currency": 2.356}]
            row = p.crypto_perf({})["rows"][0]
            self.assertEqual(row["sym"], "BTC")
            self.assertEqual(row["vals"], [None, 2.36, None, None])


class RegionalCryptoSectorsTests(unittest.TestCase):
    def test_sectors(self):
        from regional.crypto import sectors as s
        from regional.memo import MEMO
        from unittest.mock import patch
        with patch.dict(MEMO, clear=True), patch.object(s, "get") as query:
            query.return_value.json.return_value = [{"id": name, "market_cap_change_24h": v}
                for (name, _), v in zip(s.SECTORS, (-2, 1, None))]
            self.assertEqual([r["vals"] for r in s.crypto_sectors({})["rows"]], [[1], [-2]])


class RegionalCryptoEtfTests(unittest.TestCase):
    def test_etf(self):
        from regional.crypto import etf
        from regional.memo import MEMO
        from unittest.mock import patch
        with patch.dict(MEMO, clear=True), patch.object(etf, "get") as query:
            query.return_value.content = b'<table class="etf"><tr><td>1 Mar 2025</td><td>1</td><td>(12.3)</td></tr>' \
                b'<tr><td>2 Mar 2025</td><td>-</td><td>0</td></tr></table>'
            rows = etf.crypto_etf({})["rows"]
            if PUBLIC:
                self.assertFalse(rows)
                query.assert_not_called()
            else:
                self.assertEqual(rows, [{"name": "03/01", "vals": [-12.3]}])
