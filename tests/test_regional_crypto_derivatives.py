import unittest


class RegionalCryptoDerivativesTests(unittest.TestCase):
    def test_derivatives(self):
        from regional.crypto.derivatives import crypto_deriv
        from regional.memo import MEMO
        from regional.http import HTTP
        from unittest.mock import Mock, patch
        def answer(url, **kw):
            if "premiumIndex" not in url:
                raise ValueError()
            response = Mock()
            response.json.return_value = {"lastFundingRate": "0.0001"}
            return response
        with patch.dict(MEMO, clear=True), patch.object(HTTP, "get", side_effect=answer), patch("builtins.print"):
            rows = crypto_deriv({})["rows"]
            self.assertEqual([r["value"] for r in rows], ["0.0100%", "0.0100%"])


class RegionalCryptoFuturesTests(unittest.TestCase):
    def test_futures(self):
        from regional.crypto import futures as f
        from unittest.mock import patch
        with patch.object(f, "get") as query:
            query.return_value.json.side_effect = [
                {"lastFundingRate": "-0.0002"},
                [{"sumOpenInterestValue": 100}, {"sumOpenInterestValue": 150}],
                [{"longShortRatio": "1.23", "longAccount": "0.55"}]]
            self.assertEqual(f.funding("A", "A")[0]["cls"], "down")
            self.assertEqual(f.interest("A", "A")[0]["chg"], "+50.0%")
            self.assertEqual(f.ratio("A", "A")[0]["value"], "1.23")


class RegionalCryptoDvolTests(unittest.TestCase):
    def test_dvol(self):
        from regional.crypto import dvol as d
        from regional.memo import MEMO
        from unittest.mock import patch
        with patch.dict(MEMO, clear=True), patch.object(d, "get") as query:
            query.return_value.json.return_value = {"result": {"data": [[0, 0, 0, 0, 43], [0, 0, 0, 0, 45.5]]}}
            row = d.dvol("BTC", "BTC", 1000)[0]
            self.assertEqual((row["value"], row["chg"]), ("45.5", "+2.5"))
            d.dvol("BTC", "BTC", 1001)
            query.assert_called_once()
