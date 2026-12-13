import unittest


class CoastalSignalsRulesTests(unittest.TestCase):
    def test_rules(self):
        from coastal.signals import rules as m
        import tsunami_gate
        self.assertEqual([m.reach(x) for x in (6.49,6.5,7.1,7.6,7.9)],[-1,100,300,1000,None])
        self.assertEqual(m.WINDOW_S,86400)
        self.assertEqual(tsunami_gate.RULE,m.RULE)
