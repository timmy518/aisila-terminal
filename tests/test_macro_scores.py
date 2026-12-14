import unittest


class MacroDiagnosisTests(unittest.TestCase):
    def test_diagnosis(self):
        from macro.diagnosis import _diagnose
        from macro.grades import _grade
        self.assertEqual(_grade(3, [1, 2, 3, 4]), 4)
        self.assertIsNone(_diagnose(None, None, None, None, "d1"))
        breadth = {"total": 4, "adv": 3, "dec": 1, "above20": 25}
        for period, label in [("d1", "강세"), ("d20", "약세")]:
            row = _diagnose(None, None, breadth, None, period)
            self.assertEqual(row["label"], label)
            self.assertEqual(len(row["parts"]), 1)


class MacroGradesTests(unittest.TestCase):
    def test_grades(self):
        from macro.grades import _grade, scaled
        self.assertEqual([_grade(v,[-3,-1,1,3]) for v in (-4,-3,-1,1,3)],[1,2,3,4,5])
        self.assertEqual(scaled(1/3,-3,0,3),[-1,0,1])


class MacroScoreRateTests(unittest.TestCase):
    def test_score_rate(self):
        from macro.score_rate import rate_score

        path=[{"before":4,"after":v} for v in [4,4,4,3.5,5]]
        row=rate_score({"path":path})
        self.assertEqual(row[:3],("rate","금리 전망",5))
        self.assertIn("50bp",row[3])
        self.assertEqual(rate_score({"path":[{"before":4,"after":4.5}]})[2],1)


class MacroScoreTechTests(unittest.TestCase):
    def test_score_tech(self):
        from macro.score_tech import tech_score

        self.assertEqual(tech_score({"QQQ":5,"SPXT":2},1)[2],4)
        self.assertIn("크지",tech_score({"QQQ":5,"SPXT":2},1)[3])
        self.assertEqual(tech_score({"QQQ":5,"SPXT":2},1/3)[2],5)


class MacroScoreConsumerTests(unittest.TestCase):
    def test_score_consumer(self):
        from macro.score_consumer import consumer_score

        for d,expected in [(3,5),(-4,1),(0,3)]:
            self.assertEqual(consumer_score({"XLY":d,"XLP":0},1)[2],expected)


class MacroScoreBreadthTests(unittest.TestCase):
    def test_score_breadth(self):
        from macro.score_breadth import breadth_score

        b={"above20":70,"adv":0,"dec":0,"total":0}
        self.assertEqual(breadth_score(b,"d20")[2],5)
        self.assertEqual(breadth_score(b,"d1")[2],1)


class MacroScoreCreditTests(unittest.TestCase):
    def test_score_credit(self):
        from macro.score_credit import credit_score

        r={"HYG":0.5,"IEF":0}
        self.assertNotIn("스프레드",credit_score(r,None,1)[3])
        self.assertIn("0.00%",credit_score(r,{"hy_spread":0},1)[3])
        self.assertEqual(credit_score(r,None,1)[2],4)


class MacroScoreWorldTests(unittest.TestCase):
    def test_score_world(self):
        from macro.score_world import world_score

        r={"EFA":1,"EEM":5,"SPY":4}
        self.assertEqual(world_score(r,1)[2],5)
        self.assertIn("비슷",world_score(r,1)[3])
        self.assertIn("미국이",world_score(r,1/3)[3])


class MacroScoreSummaryTests(unittest.TestCase):
    def test_score_summary(self):
        from macro.score_summary import summarize_scores
        self.assertIsNone(summarize_scores([]))
        for score,label in [(2,"약세"),(3,"중립"),(4,"강세")]:
            row=summarize_scores([("a","A",score,"x"),("b","B",3,"y")])
            self.assertEqual(row["label"],label)
            self.assertEqual([v["key"] for v in row["parts"]],["a","b"])
