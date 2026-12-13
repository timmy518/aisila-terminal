import unittest


class CoastalSignalsRulesTests(unittest.TestCase):
    def test_rules(self):
        from coastal.signals import rules as m
        import tsunami_gate
        self.assertEqual([m.reach(x) for x in (6.49,6.5,7.1,7.6,7.9)],[-1,100,300,1000,None])
        self.assertEqual(m.WINDOW_S,86400)
        self.assertEqual(tsunami_gate.RULE,m.RULE)


class CoastalSignalsDistanceTests(unittest.TestCase):
    def test_distance(self):
        from coastal.signals.distance import km,num
        self.assertEqual(km(36,127,36,127),0)
        self.assertAlmostEqual(km(38,127,36,129),km(36,129,38,127))
        self.assertAlmostEqual(km(0,179,0,-179),222.39,places=2)
        self.assertIsNone(num("missing"))
        self.assertEqual(num("3.5"),3.5)
