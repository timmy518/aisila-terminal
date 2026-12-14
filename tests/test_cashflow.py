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


class CashflowIsolationTests(unittest.TestCase):
    def test_totals_are_per_request(self):
        from cashflow.report import Report
        first, second = Report(), Report()
        first.monthly_cashflow[1] = 100
        first.asset_summary["domestic_breakdown"].append({})
        self.assertEqual(first.as_dict()["total_annual_cashflow"], 100)
        self.assertEqual(second.as_dict()["total_annual_cashflow"], 0)
        self.assertEqual(second.asset_summary["domestic_breakdown"], [])


class CashflowRoutesTests(unittest.TestCase):
    def test_routes(self):
        from cashflow import routes as r
        from fastapi.testclient import TestClient
        from unittest.mock import patch
        import auth
        import main
        client = TestClient(main.app)
        self.addCleanup(client.close)
        client.headers["X-Api-Token"] = auth._api_token()
        with patch.object(r, "get_usd_krw_rate", return_value=1250), patch.object(r, "get_stock_data_us", return_value=(100, 4)):
            payload = {"manual_assets": [], "stocks": [{"market": "US", "shares": 2, "ticker": "TEST"}]}
            result = client.post("/api/simulate", json=payload)
            self.assertEqual(result.status_code, 200)
            self.assertEqual(result.json()["asset_summary"]["total_krw"], 250000)
            self.assertEqual(result.json()["monthly_cashflow"]["3"], 2500)
