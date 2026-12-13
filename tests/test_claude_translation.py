import unittest


class ClaudeTranslationFilesTests(unittest.TestCase):
    def test_files(self):
        from claude_translation import files as f
        from unittest.mock import patch
        from tempfile import TemporaryDirectory
        from pathlib import Path
        self.assertEqual(Path(f.USAGE_FILE).parent,Path(f.data_dir()))
        self.assertTrue(f.stopped())
        with TemporaryDirectory() as d, patch.object(f,"STOP_FILE",str(Path(d)/"stop")):
            self.assertFalse(f.stopped())
            Path(f.STOP_FILE).touch()
            self.assertTrue(f.stopped())


class ClaudeTranslationModelsTests(unittest.TestCase):
    def test_models(self):
        from claude_translation import models as m
        self.assertEqual(set(m.PRICE),{m.HAIKU,m.SONNET})
        self.assertTrue(all(0 < i < o for i,o in m.PRICE.values()))
        self.assertIn("en",m.HAIKU_LANGS)
        self.assertIn("ar",m.SONNET_LANGS)
        self.assertEqual(m.HAIKU_BATCH_REDO,0.25)


class ClaudeTranslationScriptsTests(unittest.TestCase):
    def test_scripts(self):
        from claude_translation.scripts import mixed,ok
        self.assertTrue(mixed("소식abc"))
        self.assertFalse(mixed("OpenAI가 소식 공개"))
        self.assertFalse(mixed("거리km"))
        self.assertTrue(ok("source","한글 소식 @example",True))
        self.assertFalse(ok("한글","한글",False))
        self.assertFalse(ok("source","한국어 text",True))
        self.assertTrue(ok("source","한국어 text",False))


class ClaudeTranslationNumbersTests(unittest.TestCase):
    def test_numbers(self):
        from claude_translation import numbers as n
        from unittest.mock import patch
        self.assertEqual(n.prep("1 crore"),"10 million")
        self.assertFalse(n.nums_ok("2 million","2억","en"))
        self.assertTrue(n.nums_why("2 million","2억","en"))
        with patch.object(n,"numcheck",None):
            self.assertEqual(n.prep("1 crore"),"1 crore")
            self.assertTrue(n.nums_ok("2 million","2억",None))
            self.assertEqual(n.nums_why("a","b","en"),"")


class ClaudeTranslationStateTests(unittest.TestCase):
    def test_state(self):
        from claude_translation import state as s
        self.assertTrue(set(s.COUNTERS)<=s.U.keys())
        self.assertNotIn("last_error",s.COUNTERS)
        self.assertNotIn("loaded",s.COUNTERS)
        self.assertIn("refusals",s.COUNTERS)


class ClaudeTranslationRestoreTests(unittest.TestCase):
    def test_restore(self):
        from claude_translation import restore as r
        from unittest.mock import patch, mock_open
        with patch.dict(r.U,loaded=False,usd=0,last_error=""), patch("builtins.open",mock_open(read_data='{"usd":1.5,"last_error":"ignored"}')) as file:
            r._load()
            r._load()
            file.assert_called_once()
            self.assertEqual((r.U["usd"],r.U["last_error"]),(1.5,""))


class ClaudeTranslationAccountingTests(unittest.TestCase):
    def test_accounting(self):
        from claude_translation import accounting as a, models as m
        from unittest.mock import patch
        from tempfile import TemporaryDirectory
        from pathlib import Path
        import json
        with TemporaryDirectory() as d, patch.object(a,"USAGE_FILE",str(Path(d)/"usage.json")), patch.dict(a.U,loaded=True,month="old",usd=100), \
             patch.object(a.time,"strftime",return_value="2026-12"):
            a._count(m.HAIKU,{"input_tokens":1000000},2)
            a._count(m.HAIKU,{"output_tokens":1000000},1)
            saved = json.loads(Path(a.USAGE_FILE).read_text(encoding="utf-8"))
            self.assertEqual(saved["usd"],sum(m.PRICE[m.HAIKU]))
            self.assertEqual(saved["models"][m.HAIKU]["titles"],3)
            self.assertEqual(set(saved),set(a.COUNTERS))
            self.assertFalse(Path(a.USAGE_FILE+".tmp").exists())


class ClaudeTranslationHistoryTests(unittest.TestCase):
    def test_history(self):
        from claude_translation import history as h
        from unittest.mock import patch
        with patch.object(h,"RECENT",[]):
            for i in range(32):
                h.note(str(i),"x"*121,"y"*122,"z"*130)
            self.assertEqual((len(h.RECENT),h.RECENT[0]["kind"]),(30,"2"))
            self.assertEqual([len(h.RECENT[-1][k]) for k in ("title","out","why")],[120,120,100])


class ClaudeTranslationModesTests(unittest.TestCase):
    def test_modes(self):
        from claude_translation import modes as m
        from unittest.mock import patch
        with patch.dict(m.MODE_NOW):
            self.assertEqual(m.mode({"claude_mode":"bad"}),"haiku")
            conf = {"claude_mode":" Haiku_Gemini ","claude_haiku_langs":["en"]}
            titles = ["a","b","c","a"]
            self.assertEqual(m.route(titles,conf,{"a":"en","b":"fr"}),(["a","c","a"],["b"]))
            self.assertEqual(m.route(titles,{},{"a":"en","b":"fr"}),(titles,[]))
            self.assertEqual(m._haiku_langs({"claude_haiku_langs":[]}),set())


class ClaudeTranslationBudgetTests(unittest.TestCase):
    def test_budget(self):
        from claude_translation import budget as b
        from unittest.mock import patch
        with patch.object(b.secret_vault,"get_secret") as lookup:
            with self.assertRaises(RuntimeError):
                b._check_cap({})
            lookup.assert_not_called()
            with patch.object(b,"stopped",return_value=False),patch.dict(b.U,loaded=True,usd=1,month="2026-01"),patch.object(b.time,"strftime",return_value="2026-01"):
                lookup.return_value = "sample"
                with self.assertRaises(RuntimeError):
                    b._check_cap({"claude_month_usd":1})
                self.assertEqual(b._check_cap({"claude_month_usd":2}),"sample")


class ClaudeTranslationFormatTests(unittest.TestCase):
    def test_format(self):
        from claude_translation.format import SCHEMA, HAIKU_EXTRA
        self.assertEqual(SCHEMA["required"],["translations"])
        self.assertFalse(SCHEMA["additionalProperties"])
        self.assertEqual(SCHEMA["properties"]["translations"]["items"]["type"],"string")
        self.assertTrue(HAIKU_EXTRA.strip())


class ClaudeTranslationClientTests(unittest.TestCase):
    def test_client(self):
        from claude_translation import client as c
        from unittest.mock import patch
        with patch.object(c.requests,"post") as send, patch.object(c,"_count") as count, patch.dict(c.U,refusals=0):
            with self.assertRaises(RuntimeError):
                c._ask(c.HAIKU,"",["a"],"fixture")
            send.assert_not_called()
            with patch.object(c,"stopped",return_value=False):
                send.return_value.status_code=200
                def response(text):
                    return {"content":[{"type":"text","text":text}]}
                send.return_value.json.side_effect=[response('{"translations":["가"]}'),response('{"translations":[]}'),{"stop_reason":"refusal"}]
                self.assertEqual(c._ask(c.HAIKU,"",["a"],"fixture"),["가"])
                self.assertIsNone(c._ask(c.HAIKU,"",["a"],"fixture"))
                self.assertIsNone(c._ask(c.HAIKU,"",["a"],"fixture"))
                self.assertEqual((count.call_count,c.U["refusals"]),(3,1))


class ClaudeTranslationStatusTests(unittest.TestCase):
    def test_status(self):
        from claude_translation import status as s
        from unittest.mock import patch
        with patch.dict(s.U,loaded=True,usd=1.23456),patch.dict(s.MODE_NOW),patch.object(s,"RECENT",[{"kind":"example"}]):
            result = s.status({"claude_mode":"haiku_only"})
            self.assertTrue(result["mode"].startswith("haiku_only"))
            self.assertTrue(result["stopped"])
            self.assertEqual(result["month_usd"],1.2346)
            self.assertIsNot(result["recent"],s.RECENT)


class ClaudeTranslationBatchTests(unittest.TestCase):
    def test_batch(self):
        from claude_translation import batch as b
        from unittest.mock import patch
        with patch.dict(b.U,batch_redo=0), patch.object(b,"note") as note:
            def trial(total,bad,strict=True,word="bad"):
                return b.review_batch(["A"]*total,range(total),[word]*bad+["성공"]*(total-bad),{},"target",strict=strict)
            self.assertIsNotNone(trial(4,2))
            self.assertIsNotNone(trial(13,3))
            self.assertIsNone(trial(12,3))
            self.assertIsNotNone(trial(4,4,False,"소식 word"))
            self.assertIsNone(trial(4,4,True,"소식 word"))
            self.assertEqual((b.U["batch_redo"],note.call_count),(2,2))


class ClaudeTranslationRetryNoteTests(unittest.TestCase):
    def test_retry_note(self):
        from claude_translation import retry_note as r
        from unittest.mock import patch
        with patch.dict(r.U,retries=0,num_haiku=0),patch.object(r,"note") as record:
            r.record_retry("A","bad","en","next")
            r.record_retry("1000","소식 2000","en","other")
            self.assertEqual((r.U["retries"],r.U["num_haiku"]),(2,1))
            self.assertEqual(record.call_args_list[0].args[3],"글자 검사")
            self.assertIn("other",record.call_args.args[0])
            self.assertTrue(record.call_args.args[3])


class ClaudeTranslationRetryNumbersTests(unittest.TestCase):
    def test_retry_numbers(self):
        from claude_translation import retry_numbers as r
        from unittest.mock import patch
        out = ["소식 2000"]
        failure = OSError()
        with patch.dict(r.U,num_sonnet=0,num_left=0),patch.object(r,"note"),patch.object(r,"_ask",side_effect=[["소식 1000"],failure]) as call:
            args = (["1000"],[0],{},"p","fixture",out,None)
            self.assertIsNone(r.retry_numbers(*args))
            self.assertEqual(out,["소식 1000"])
            self.assertTrue(call.call_args.kwargs["careful"])
            self.assertIs(r.retry_numbers(*args),failure)
            self.assertEqual((out,r.U["num_sonnet"],r.U["num_left"]),(["소식 1000"],2,1))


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


class ClaudeTranslationEntryTests(unittest.TestCase):
    def test_entry(self):
        import claude_tr as t
        from claude_translation import modes
        from unittest.mock import patch
        with patch.dict(modes.MODE_NOW),patch.object(t,"_translate_haiku") as single,patch.object(t,"_translate_haiku_sonnet") as dual,patch.object(t,"translate_mixed") as mixed:
            with self.assertRaises(RuntimeError):
                t.translate(["a"],{}, {},set(),"")
            dual.assert_not_called()
            with patch.object(t,"_check_cap",return_value="fixture"):
                for mode in ("haiku_only","haiku_gemini","mixed","haiku"):
                    t.translate(["a"],{"claude_mode":mode},{},set(),"")
                self.assertEqual([call.kwargs["only"] for call in single.call_args_list],[True,False])
                dual.assert_called_once()
                mixed.assert_called_once()
        self.assertTrue(all(callable(getattr(t,name)) for name in t.__all__))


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
