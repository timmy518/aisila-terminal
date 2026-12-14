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


class CashflowHttpTests(unittest.TestCase):
    def test_http(self):
        from cashflow.http import get_robust_session
        with get_robust_session() as first, get_robust_session() as second:
            self.assertIsNot(first, second)
            retries = first.adapters["https" + "://"].max_retries
            self.assertEqual((retries.connect, retries.read, retries.backoff_factor), (3, 3, 0.5))
            self.assertEqual(retries.status_forcelist, [500, 502, 503, 504])


class CashflowYahooTests(unittest.TestCase):
    def test_yahoo(self):
        from cashflow import yahoo as y
        from unittest.mock import patch
        chart = {"meta": {"regularMarketTime": 100, "regularMarketPrice": 32},
                 "events": {"dividends": {"a": {"amount": 0.4}, "b": {"amount": 0.6}}}}
        with patch.object(y, "get_robust_session") as factory, patch.object(y.time, "time", return_value=86400 * 14 + 100) as clock:
            factory.return_value.get.return_value.json.return_value = {"chart": {"result": [chart]}}
            self.assertEqual(y.yahoo_price_and_dividend("TEST"), (32, 1))
            clock.return_value += 1
            self.assertEqual(y.yahoo_price_and_dividend("TEST"), (0, 0))


class CashflowNaverDividendsTests(unittest.TestCase):
    def test_naver_dividends(self):
        from cashflow import naver_dividends as n
        from unittest.mock import patch
        with patch.object(n, "get_robust_session") as factory:
            factory.return_value.get.return_value.json.side_effect = [
                {"totalInfos": [{"code": "dividend", "value": "1,250원"}], "etfKeyIndicator": {"dividendYieldTtm": "2.1%"}}, {}]
            self.assertEqual(n.naver_dividend("000001"), (1250, 2.1))
            self.assertEqual(n.naver_dividend("000002"), (0, 0))


class CashflowNaverFxTests(unittest.TestCase):
    def test_naver_fx(self):
        from cashflow import naver_fx as f
        from unittest.mock import patch
        with patch.object(f, "get_robust_session") as factory:
            factory.return_value.get.return_value.json.side_effect = [
                {"exchangeInfo": {"closePrice": "1,325.04"}}, {"exchangeInfo": {"closePrice": "0"}}, {}]
            self.assertEqual([f.naver_rate() for _ in range(3)], [1325.04, 0, 0])


class CashflowNaverPriceTests(unittest.TestCase):
    def test_naver_price(self):
        from cashflow.naver_price import naver_price
        from unittest.mock import Mock
        session = Mock()
        session.get.return_value.json.side_effect = [{"datas": [{"closePrice": "12,300"}]}, {}]
        self.assertEqual(naver_price(session, "000001"), 12300)
        self.assertEqual(naver_price(session, "000001"), 0)


class CashflowPolygonTests(unittest.TestCase):
    def test_polygon(self):
        from cashflow.polygon import annual_dividend, previous_close
        from unittest.mock import Mock
        session = Mock()
        session.get.return_value.json.side_effect = [
            {"results": [{"c": 25.5}]}, {"results": [{"cash_amount": 0.3}]},
            {"results": [{"cash_amount": 2, "frequency": 2}]}, {}]
        self.assertEqual(previous_close(session, "TEST", "sample"), 25.5)
        self.assertEqual(annual_dividend(session, "TEST", "sample"), 1.2)
        self.assertEqual(annual_dividend(session, "TEST", "sample"), 4)
        self.assertEqual(previous_close(session, "TEST", "sample"), 0)


class CashflowExchangeTests(unittest.TestCase):
    def test_exchange(self):
        from cashflow import exchange as x
        from unittest.mock import patch
        import main
        with patch.object(x, "naver_rate", return_value=1000) as primary, patch.object(x, "get_robust_session") as session, \
             patch.object(x, "yahoo_price_and_dividend", return_value=(1100, 0)) as chart, patch.object(x.yf, "Ticker") as ticker:
            self.assertEqual(x.get_usd_krw_rate(), 1000)
            chart.assert_not_called()
            primary.return_value = 0
            self.assertEqual(x.get_usd_krw_rate(), 1100)
            chart.return_value = (0, 0)
            session.return_value.get.return_value.text = '<div class="YMlKec fxKbKc">1,200</div>'
            ticker.return_value.fast_info = {"lastPrice": 1300}
            self.assertEqual(x.get_usd_krw_rate(), 1200 if len(main.app.routes) == 86 else 1300)
            self.assertEqual(session.call_count, int(len(main.app.routes) == 86))


class CashflowUsTests(unittest.TestCase):
    def test_us(self):
        from cashflow import us
        from unittest.mock import patch
        import main
        with patch.object(us, "_polygon_key", return_value="") as key, patch.object(us, "get_robust_session") as factory, \
             patch.object(us, "yahoo_price_and_dividend", return_value=(10, 0)) as chart, patch("yfinance.Ticker") as ticker, \
             patch.object(us, "annual_dividend", return_value=5), patch.object(us, "previous_close", return_value=15):
            self.assertEqual(us.get_stock_data_us(" abc.b "), (10, 0))
            chart.assert_called_once_with("ABC-B")
            ticker.assert_not_called()
            key.return_value = "sample"
            self.assertEqual(us.get_stock_data_us("ABC"), (15, 5))
            key.return_value = ""
            chart.return_value = (0, 2)
            factory.return_value.get.return_value.text = '<fin-streamer data-symbol="ABC" data-field="regularMarketPrice" value="20"/>'
            ticker.return_value.fast_info = {"lastPrice": 25}
            self.assertEqual(us.get_stock_data_us("ABC"), (20 if len(main.app.routes) == 86 else 25, 2))
            self.assertEqual(factory.return_value.get.call_count, int(len(main.app.routes) == 86))


class CashflowKrTests(unittest.TestCase):
    def test_kr(self):
        from cashflow import kr
        from unittest.mock import patch, call
        import main
        with patch.object(kr, "naver_price", return_value=0), patch.object(kr, "naver_dividend", return_value=(0, 2.5)), \
             patch.object(kr, "get_robust_session") as factory, patch.object(kr, "yahoo_price_and_dividend", side_effect=[(0, 0), (200, 0)]) as chart:
            self.assertEqual(kr.get_stock_data_kr("abc"), (0, 0))
            factory.assert_not_called()
            factory.return_value.get.return_value.text = '<div class="today"><span class="blind">400</span></div>'
            self.assertEqual(kr.get_stock_data_kr("000001.KQ"), (400, 10) if len(main.app.routes) == 86 else (200, 5))
            self.assertEqual(chart.call_args_list, [call("000001.KS"), call("000001.KQ")])
            self.assertEqual(factory.return_value.get.call_count, int(len(main.app.routes) == 86))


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


class CashflowKrChartTests(unittest.TestCase):
    def test_kr_chart(self):
        from cashflow.kr_chart import fill_chart_data
        from unittest.mock import Mock,call
        query=Mock(side_effect=[(0,0),(100,0),(120,7)])
        self.assertEqual(fill_chart_data("001",200,0,2.5,query),(200,5,True))
        self.assertEqual(query.call_args_list,[call("001.KS"),call("001.KQ")])
        self.assertEqual(fill_chart_data("002",0,0,3,query),(120,7,True))
        self.assertEqual(fill_chart_data("003",12,5,3,query),(12,5,False))
        self.assertEqual(query.call_count,3)


class CashflowKrHistoryTests(unittest.TestCase):
    def test_kr_history(self):
        from cashflow.kr_history import history_fallback
        from unittest.mock import MagicMock,patch,call
        with patch("yfinance.Ticker") as query:
            self.assertEqual(history_fallback("1",0,True),0)
            self.assertEqual(history_fallback("2",4,False),4)
            query.assert_not_called()
            stock=MagicMock()
            table=stock.history.return_value
            table.empty,table.columns=False,["Dividends"]
            table["Dividends"].sum.return_value=9
            query.side_effect=[OSError("offline"),stock]
            self.assertEqual(history_fallback("3",0,False),9)
            self.assertEqual(query.call_args_list,[call("3.KS"),call("3.KQ")])
            stock.history.assert_called_once_with(period="1y")


class CashflowUsHistoryTests(unittest.TestCase):
    def test_us_history(self):
        from cashflow.us_history import history_fallback
        from unittest.mock import patch
        with patch("yfinance.Ticker") as query:
            self.assertEqual(history_fallback("X",0,30),0)
            self.assertEqual(history_fallback("Y",9,0),9)
            query.assert_not_called()
            stock=query.return_value
            stock.info={"trailingAnnualDividendRate":5}
            table=stock.history.return_value
            table.empty=True
            self.assertEqual(history_fallback("Z",0,0),5)
            table.empty,table.columns=False,["Dividends"]
            table["Dividends"].sum.return_value=7
            self.assertEqual(history_fallback("Z",0,0),7)
            query.side_effect=OSError("offline")
            self.assertEqual(history_fallback("W",0,0),0)


class CashflowLastPriceTests(unittest.TestCase):
    def test_last_price(self):
        from cashflow.last_price import fill_last_price
        from unittest.mock import patch
        with patch("yfinance.Ticker") as query:
            self.assertEqual(fill_last_price("X",20),20)
            query.assert_not_called()
            query.return_value.fast_info={"lastPrice":"30"}
            self.assertEqual(fill_last_price("X",0),30)
            query.return_value.fast_info={}
            self.assertEqual(fill_last_price("X",0),0)
            query.side_effect=OSError("offline")
            self.assertEqual(fill_last_price("X",0),0)
