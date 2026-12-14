import unittest


class ClaudeTranslationSelectionTests(unittest.TestCase):
    def test_selection(self):
        from claude_translation.selection import split_mixed
        conf={"claude_haiku_langs":["en","fr"],"claude_sonnet_langs":["fr"]}
        args = (list("abcd"),conf,{"a":"fr","b":"en","c":"en"},{"b"})
        self.assertEqual(split_mixed(*args),([2],[0,1,3]))
        conf["claude_sonnet_market"]=False
        self.assertEqual(split_mixed(*args),([1,2],[0,3]))


class ClaudeTranslationSingleTests(unittest.TestCase):
    def test_single(self):
        from claude_translation import single as h
        from unittest.mock import patch
        failed = set()
        args = (["one","two"],{"claude_haiku_langs":["en"]},{"one":"en","two":"fr"},"","sample",failed)
        with patch.dict(h.U,to_next=0),patch.object(h,"_ask",side_effect=[["소식"],["소식","bad"],OSError()]) as ask,patch.object(h,"record_retry"):
            self.assertEqual(h._translate_haiku(*args),["소식",None])
            self.assertFalse(failed)
            self.assertEqual(ask.call_args.args[2],["one"])
            self.assertEqual(h._translate_haiku(*args,only=True),["소식",None])
            self.assertEqual(failed,{1})
            failed.clear()
            with self.assertRaises(OSError):
                h._translate_haiku(*args,only=True)
            self.assertFalse(failed)
            self.assertEqual(h.U["to_next"],1)


class ClaudeTranslationCascadeTests(unittest.TestCase):
    def test_cascade(self):
        from claude_translation import cascade as c, state
        from unittest.mock import patch
        failed = set()
        args = (["one","two","three"],{"claude_haiku_langs":["en"]},{"one":"en","two":"fr","three":"en"},"","sample",failed)
        with patch.dict(state.U,sonnet_lang=0,sonnet_failed=0),patch.object(c,"_ask",side_effect=[["가","bad"],["나","다"]]) as ask, \
             patch.object(c,"_check_cap") as cap, patch("claude_translation.haiku_results.record_retry"):
            self.assertEqual(c._translate_haiku_sonnet(*args),["가","나","다"])
            cap.assert_called_once()
            self.assertEqual([v.args[2] for v in ask.call_args_list],[["one","three"],["two","three"]])
            self.assertEqual(state.U["sonnet_lang"],1)
            self.assertFalse(failed)


class ClaudeTranslationMixedTests(unittest.TestCase):
    def test_mixed(self):
        from claude_translation import mixed as m
        from unittest.mock import patch
        with patch.object(m,"_ask",side_effect=[["첫째"],RuntimeError("offline")]),patch.dict(m.U,to_next=0),patch("claude_translation.mixed_results.note"):
            out = m.translate_mixed(["a","b"],{"claude_haiku_langs":["en"]},{"a":"en","b":"en"},{"b"},"","sample")
            self.assertEqual(out,["첫째",None])
            self.assertEqual(m.U["to_next"],1)
            self.assertIn("offline",m.U["last_error"])


class ClaudeTranslationLanguagesTests(unittest.TestCase):
    def test_languages(self):
        from claude_translation import languages as m
        from unittest.mock import patch
        with patch.dict(m.U,sonnet_lang=0):
            result=m.split_languages(["a","b","c","d"],{"claude_haiku_langs":["en"]},{"a":"fr","b":"en","d":"ja"})
            self.assertEqual(result,([None]*4,[1,2],[0,3]))
            self.assertEqual(m.U["sonnet_lang"],2)


class ClaudeTranslationHaikuResultsTests(unittest.TestCase):
    def test_haiku_results(self):
        from claude_translation import haiku_results as m
        from unittest.mock import patch
        out=[None]*4
        queue=[1]
        with patch.object(m,"record_retry") as note,patch.object(m,"ok",side_effect=[True,False,True]),patch.object(m,"nums_ok",side_effect=[True,False]):
            m.apply_haiku(["a","b","c","d"],[0,2,3],[" 하나 ","bad","틀림"],{},out,queue)
            self.assertEqual(out,["하나",None,None,None])
            self.assertEqual(queue,[1,2,3])
            self.assertEqual(note.call_count,2)


class ClaudeTranslationSonnetResultsTests(unittest.TestCase):
    def test_sonnet_results(self):
        from claude_translation import sonnet_results as m
        from unittest.mock import patch
        out=[None]*3
        failed=set()
        with patch.dict(m.U,sonnet_failed=0),patch.object(m,"note") as note,patch.object(m,"ok",side_effect=[True,False,True]),patch.object(m,"nums_ok",side_effect=[False,True]):
            retry=m.review_sonnet(["a","b","c"],[2,0,1],["숫자","bad","결과"],{},out,failed)
            self.assertEqual((retry,failed,out),([2],{0},[None,"결과","숫자"]))
            self.assertEqual(m.U["sonnet_failed"],1)
            note.assert_called_once()


class ClaudeTranslationCascadeResultTests(unittest.TestCase):
    def test_cascade_result(self):
        from claude_translation import cascade_result as m
        from unittest.mock import patch
        with patch.dict(m.U,to_next=0,last_error=""):
            self.assertEqual(m.finish_cascade(["ok",None],None,RuntimeError("sample")),["ok",None])
            self.assertEqual(m.U["to_next"],1)
            self.assertTrue(m.U["last_error"])
            with self.assertRaisesRegex(ValueError,"first"):
                m.finish_cascade([None],ValueError("first"),RuntimeError("second"))
            self.assertEqual(m.U["to_next"],1)


class ClaudeTranslationMixedResultsTests(unittest.TestCase):
    def test_mixed_results(self):
        from claude_translation import mixed_results as m
        from unittest.mock import patch
        out=["기존",None,None]
        with patch.object(m,"note") as note,patch.object(m,"ok",side_effect=[True,False]),patch.object(m,"nums_ok",return_value=False):
            again=m.review_mixed(["a","b","c"],[1,2],["결과","bad"],{},out)
            self.assertEqual(out,["기존","결과",None])
            self.assertEqual(again,[1])
            note.assert_called_once()
