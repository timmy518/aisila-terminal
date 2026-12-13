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


class BrokerQuotaTests(unittest.TestCase):
    def test_quota(self):
        from broker import quota as q
        from unittest.mock import patch
        with patch.object(q,"GROUPS",{}), patch.object(q.time,"time",return_value=100):
            g = q.group("STOCK")
            self.assertEqual(q.limit_of("STOCK"),5)
            g.update(seen=2,hist=[90,91,99])
            self.assertEqual(q.usage("STOCK"),0.1)
            self.assertEqual(g["hist"],[91,99])
            self.assertIsNot(g,q.group("AUTH"))


class BrokerPacingTests(unittest.TestCase):
    def test_pacing(self):
        from broker import pacing as p, quota
        from unittest.mock import patch
        with patch.object(quota, "GROUPS",{}), patch.object(p.time,"time",return_value=100), patch.object(p.time,"sleep") as wait:
            group = p.group("STOCK")
            group.update(pause=104,next=102)
            wait.side_effect = lambda delay: self.assertFalse(group["lock"].locked())
            p.pace("STOCK")
            wait.assert_called_once_with(4)
            self.assertAlmostEqual(group["next"],104.25)
