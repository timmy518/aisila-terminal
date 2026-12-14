import unittest


class RegionalCryptoNetworkTests(unittest.TestCase):
    def test_network(self):
        from regional.crypto.network import crypto_premium
        from regional.memo import MEMO
        from regional.http import HTTP
        from unittest.mock import Mock, patch
        def answer(url, **kw):
            if "mempool" not in url:
                raise ValueError()
            response = Mock()
            response.json.return_value = {"fastestFee": 4, "hourFee": 1}
            return response
        with patch.dict(MEMO, clear=True), patch.object(HTTP, "get", side_effect=answer), patch("builtins.print"):
            self.assertEqual(crypto_premium({})["rows"][0]["value"], "4 sat/vB")


class RegionalCryptoPremiumTests(unittest.TestCase):
    def test_premium(self):
        from regional.crypto import premium as p
        from unittest.mock import patch
        up = [{"market": "KRW-BTC", "trade_price": 11000}, {"market": "KRW-USDT", "trade_price": 1000}]
        with patch.object(p, "get") as send:
            send.return_value.json.side_effect = [up, {"price": 11}, {"price": 10}, up, {"price": 11}, RuntimeError()]
            ctx = {"px": {"KRW=X": [(1, 1000)]}}
            self.assertEqual([r["value"] for r in p.premium(ctx)], ["+10.00%", "0.00%", "+10.000%"])
            self.assertEqual([r["value"] for r in p.premium(ctx)], ["0.00%", "0.00%"])


class RegionalCryptoHashrateTests(unittest.TestCase):
    def test_hashrate(self):
        from regional.crypto import hashrate as h
        from regional.memo import MEMO
        from unittest.mock import patch
        with patch.dict(MEMO, clear=True), patch.object(h, "get") as query:
            query.return_value.json.return_value = {"values": [{"y": 1e6}] * 30 + [{"y": 2e6}]}
            row = h.hashrate()[0]
            self.assertEqual((row["value"], row["chg"]), ("2 EH/s", "+100.0%"))


class RegionalCryptoFeesTests(unittest.TestCase):
    def test_fees(self):
        from regional.crypto import fees
        from unittest.mock import patch
        with patch.object(fees, "get") as query:
            query.return_value.json.return_value = {"fastestFee": 9, "hourFee": 4}
            self.assertEqual(fees.fees()[0]["chg"], "느리게 4")
