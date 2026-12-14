import unittest


class TranslationRetryPolicyTests(unittest.TestCase):
    def test_retry_policy(self):
        from translation import retry_policy as p, continuous, status
        self.assertEqual((p.TR_CLAUDE_NO_SEC,p.TR_CLAUDE_NO_MAX,p.TR_CLAUDE_PAR),(48*3600,50000,2))
        self.assertEqual(continuous.TR_CLAUDE_NO_SEC,p.TR_CLAUDE_NO_SEC)
        self.assertEqual(status.TR_CLAUDE_NO_SEC,p.TR_CLAUDE_NO_SEC)


class TranslationRejectionsTests(unittest.TestCase):
    def test_rejections(self):
        from translation import rejections as m
        from unittest.mock import patch
        rows={"old":9,"edge":10,"recent":11}
        with patch.dict(m.TR,claude_no=rows):
            result=m.active_rejections(10+48*3600)
            self.assertIs(result,rows)
            self.assertEqual(result,{"recent":11})


class TranslationResultsTests(unittest.TestCase):
    def test_results(self):
        from translation.results import translated_titles
        self.assertEqual(translated_titles(["a","b","c","d"],[" 결과  ",None,0," "]),{"a":"결과","c":"0"})
        self.assertEqual(translated_titles([],[]),{})


class TranslationQualityTests(unittest.TestCase):
    def test_quality(self):
        from translation import quality as m
        from unittest.mock import patch
        with patch.dict(m.TR,gemini_num_off=0),patch.object(m,"claude_tr") as guard:
            good={"a":"bad","b":"번역2","c":"번역3"}
            guard.ok.side_effect=[False,True,True]
            guard.nums_ok.side_effect=[False,True]
            m.check_translation("apps-script",good,{})
            guard.ok.assert_not_called()
            m.check_translation("gemini",good,{"b":"ja"})
            self.assertEqual(good,{"b":"번역2","c":"번역3"})
            self.assertEqual(m.TR["gemini_num_off"],1)
            self.assertEqual(guard.note.call_count,2)
            guard.nums_why.assert_called_once_with("b","번역2","ja")


class TranslationCooldownsTests(unittest.TestCase):
    def test_cooldowns(self):
        from translation.cooldowns import prune_cooldowns
        rows={i:i for i in range(5000)}
        prune_cooldowns(rows,100)
        self.assertEqual(len(rows),5000)
        rows[5000]=5000
        prune_cooldowns(rows,100)
        self.assertEqual(len(rows),4900)
        self.assertEqual(min(rows),101)


class TranslationAcceptedTests(unittest.TestCase):
    def test_accepted(self):
        from translation import accepted as m
        from unittest.mock import patch
        cache={"a":"기존"}
        new={}
        with patch.object(m,"_tr_ok") as ok:
            m.store_titles("test",{"b":"결과"},new,cache)
            self.assertEqual(new,{"b":"결과"})
            self.assertEqual(cache,{"a":"기존","b":"결과"})
            ok.assert_called_once_with("test",1)
