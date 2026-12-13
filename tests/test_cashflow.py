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


class CashflowValidationTests(unittest.TestCase):
    def test_validation(self):
        from fastapi.testclient import TestClient
        import main
        import auth
        client = TestClient(main.app)
        self.addCleanup(client.close)
        client.headers["X-Api-Token"] = auth._api_token()
        valid = {"ticker": "TEST", "shares": 3, "market": "US"}
        invalid = dict(valid, market="invalid")
        for entries in [[invalid], [valid, invalid]]:
            result = client.post("/api/simulate", json={"manual_assets": [], "stocks": entries})
            self.assertEqual(result.status_code, 422)
            self.assertEqual(result.json()["detail"][0]["loc"][-1], "market")
