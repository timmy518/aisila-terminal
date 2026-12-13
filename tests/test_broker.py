import unittest


class BrokerLimitsTests(unittest.TestCase):
    def test_limits(self):
        from broker.limits import ALLOWED, DOC_LIMIT, SAFETY
        def categories(url):
            return [g for rx,g in ALLOWED if rx.fullmatch(url)]
        self.assertEqual(categories("/api/v1/prices"), ["MARKET_DATA"])
        self.assertEqual(categories("/api/v1/stocks/000001/securities-lending"), ["STOCK_TRADING_TREND"])
        self.assertEqual(categories("/api/v1/not-allowed"), [])
        self.assertTrue({g for _,g in ALLOWED} <= set(DOC_LIMIT))
        self.assertEqual(SAFETY,0.8)
