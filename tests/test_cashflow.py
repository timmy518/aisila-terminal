import unittest


class CashflowModelsTests(unittest.TestCase):
    def test_models(self):
        from cashflow.models import PortfolioRequest
        from pydantic import ValidationError
        input_data = {"manual_assets": [{"asset_type": "deposit", "name": "sample", "principal": 1000,
                                         "annual_rate": 0.04, "payment_frequency": 1}],
                      "stocks": [{"ticker": "TEST", "shares": 2, "market": "US"}]}
        portfolio = PortfolioRequest(**input_data)
        self.assertEqual(portfolio.manual_assets[0].interest_type, "simple")
        self.assertFalse(portfolio.stocks[0].apply_tax)
        self.assertTrue(portfolio.stocks[0].apply_health)
        with self.assertRaises(ValidationError):
            PortfolioRequest(manual_assets=[{}], stocks=[])
