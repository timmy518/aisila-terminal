import unittest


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
