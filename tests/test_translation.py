import unittest


class TranslationClaudeTests(unittest.TestCase):
    def test_claude(self):
        from translation.claude import claude_tr
        self.assertIsNotNone(claude_tr)
        self.assertTrue(claude_tr.stopped())


class TranslationLinksTests(unittest.TestCase):
    def test_links(self):
        from translation.links import _link_only
        url = "https" + "://example.org/a"
        self.assertTrue(_link_only(url))
        self.assertTrue(_link_only("RT: " + url))
        self.assertFalse(_link_only("report " + url))
        self.assertFalse(_link_only(""))


class TranslationBatchesTests(unittest.TestCase):
    def test_batches(self):
        from translation.batches import TR_BATCH, TR_BATCH_CHARS, _tr_chunks
        self.assertEqual(_tr_chunks([]), [])
        self.assertEqual(list(map(len, _tr_chunks(["a"] * (TR_BATCH + 1)))), [TR_BATCH, 1])
        texts = ["a" * TR_BATCH_CHARS, "b", "c" * (TR_BATCH_CHARS + 1)]
        self.assertEqual(_tr_chunks(texts), [[s] for s in texts])


class TranslationPromptsTests(unittest.TestCase):
    def test_prompts(self):
        from translation.prompts import TR_PROMPT, TR_PROMPT_SOCIAL
        suffix = TR_PROMPT[TR_PROMPT.index("Use the terms Korean financial media use"):]
        self.assertTrue(TR_PROMPT_SOCIAL.endswith(suffix))
        self.assertIn("@handles", TR_PROMPT_SOCIAL)


class TranslationEnginesTests(unittest.TestCase):
    def test_engines(self):
        from translation import engines as e
        from unittest.mock import patch
        with patch.object(e, "_tr_has", return_value=True), patch.dict(e.TR, skip={}, errors={}, stats={}), \
             patch.object(e.time, "time", return_value=1000), patch("builtins.print"):
            self.assertEqual(e._tr_ready({}), ["gemini", "apps-script"])
            self.assertEqual(e._tr_ready({"claude_mode": "haiku_only"}), [])
            e._tr_fail("gemini", RuntimeError("HTTP 429"))
            self.assertEqual(e.TR["skip"]["gemini"], 2800)
            self.assertEqual(e._tr_ready({}), ["apps-script"])
            e._tr_fail("apps-script", RuntimeError("응답 깨짐"))
            self.assertNotIn("apps-script", e.TR["skip"])
            e._tr_ok("apps-script", 3)
            self.assertEqual(e.TR["stats"]["apps-script"]["titles"], 3)
            self.assertNotIn("apps-script", e.TR["errors"])


class TranslationCacheTests(unittest.TestCase):
    def test_cache(self):
        from translation import cache as c
        from unittest.mock import patch
        from pathlib import Path
        import tempfile, json
        with tempfile.TemporaryDirectory() as tmp, patch.dict(c.TR, cache=None):
            path, log = Path(tmp, "main.json"), Path(tmp, "delta.jsonl")
            path.write_text('{"first": "먼저"}', encoding="utf-8")
            log.write_text('["more", "추가"]\n["bad"', encoding="utf-8")
            with patch.object(c, "TR_FILE", str(path)), patch.object(c, "TR_LOG", str(log)), patch.object(c, "TR_CACHE_MAX", 2):
                data = c._tr_cache()
                self.assertEqual(data, {"first": "먼저", "more": "추가"})
                data["latest"] = "최근"
                c.TR["saved_at"] = 0
                c._tr_save({"latest": "최근"})
                self.assertEqual(json.loads(path.read_text(encoding="utf-8")), {"more": "추가", "latest": "최근"})
                self.assertEqual(log.read_bytes(), b"")


class TranslationPrepareTests(unittest.TestCase):
    def test_prepare(self):
        from translation import prepare as p
        from unittest.mock import patch
        titles = ["first", "second"]
        with patch.object(p.claude_tr, "prep", side_effect=str.upper):
            self.assertEqual(p._tr_prep(titles), ["FIRST", "SECOND"])
        with patch.object(p, "claude_tr", None):
            self.assertEqual(p._tr_prep(titles), ["first", "second"])


class TranslationGeminiTests(unittest.TestCase):
    def test_gemini(self):
        from translation import gemini as g
        from unittest.mock import patch, Mock
        bad, ok = Mock(status_code=404), Mock(status_code=200)
        ok.json.return_value = {"candidates": [{"content": {"parts": [{"text": '["번역"]'}]}}]}
        with patch.dict(g.TR, model={}, model_skip={}), patch.object(g, "GEMINI_MODELS", ["other"]), \
             patch.object(g.requests, "post", side_effect=[bad, ok, ok]) as send:
            for _ in range(2):
                self.assertEqual(g._translate_gemini(["test"], "example", "missing"), ["번역"])
            self.assertEqual(send.call_count, 3)
            self.assertEqual(g.TR["model"]["missing"], "other")
            self.assertIn("missing", g.TR["model_skip"])


class TranslationAppsScriptTests(unittest.TestCase):
    def test_apps_script(self):
        from translation import apps_script as a
        from unittest.mock import patch
        with patch.object(a, "_translate_gas", side_effect=[["가", "다"], ["나"], []]) as send, patch.object(a.time, "sleep"):
            self.assertEqual(a._translate_gas_mixed(["A", "B", "C"], "mock", {"B": "fr"}), ["가", "나", "다"])
            self.assertEqual(send.call_args_list[0].args[0], ["A", "C"])
            with self.assertRaises(RuntimeError):
                a._translate_gas_mixed(["x"], "mock", {})


class TranslationDispatchTests(unittest.TestCase):
    def test_dispatch(self):
        from translation import dispatch as d, providers as p
        from social.service import SOCIAL
        from translation.links import TR_LINK_KO
        from unittest.mock import patch
        link = "https" + "://example.org"
        with patch.object(d, "settings", return_value={}), patch.object(d, "_tr_cache", return_value={}), \
             patch.object(d, "_tr_save") as save, patch("translation.engines._tr_configured", return_value=["apps-script"]), \
             patch.object(p.secret_vault, "get_secret", return_value="example"), patch.object(p, "_translate_gas", return_value=["결과"]) as translate, \
             patch.dict(d.TR, errors={}, skip={}, busy=True, giveup={}, claude_no={}, stats={}), patch.object(SOCIAL, "data", [{"title": "Test", "lang": "fr"}]):
            d._translate_pending(["Test", "Test", "123", "한글", link])
            translate.assert_called_once_with(["Test"], "example", "fr")
            self.assertEqual(save.call_args.args[0], {"Test": "결과", "123": "123", "한글": "한글", link: TR_LINK_KO})
            self.assertFalse(d.TR["busy"])
            self.assertEqual(d.TR["errors"], {})


class TranslationServiceTests(unittest.TestCase):
    def test_service(self):
        from translation import service as s
        from unittest.mock import patch
        with patch.object(s, "settings", return_value={}), patch.object(s, "_tr_configured", return_value=[]) as configured, \
             patch.object(s, "_tr_cache", return_value={"cached": "기억"}), patch.dict(s.TR, busy=True), \
             patch.object(s.threading, "Thread") as thread:
            self.assertEqual(s.translations_for(["title"]), {})
            configured.return_value = ["apps-script"]
            self.assertEqual(s.translations_for(["title"]), {"cached": "기억"})
            thread.assert_not_called()


class TranslationContinuousTests(unittest.TestCase):
    def test_continuous(self):
        from translation import continuous as c
        from unittest.mock import patch
        entry = {"title": "test", "lang": "en", "ts": 10}
        with patch.dict(c.TR_ALWAYS), patch.dict(c.TR, busy=False, giveup={}, claude_no={}), patch.dict(c.NEWS_ALL, items=[entry]), \
             patch.object(c, "settings", return_value={}) as settings, patch.object(c, "_tr_cache", return_value={}), \
             patch.object(c.NEWS, "get", return_value=[entry]), patch.object(c.SOCIAL, "get", return_value=[entry]), \
             patch.object(c, "translations_for") as send:
            seen = {"old": 0}
            c._always_tick(seen, 500000)
            self.assertEqual(seen, {})
            settings.return_value = {"translate_always": True}
            c._always_tick(seen, 500000)
            self.assertEqual(c.TR_ALWAYS["waiting"], 1)
            c._always_tick(seen, 500000 + c.TR_ALWAYS_WAIT)
            send.assert_called_once_with(["test"])


class TranslationRoutesTests(unittest.TestCase):
    def test_routes(self):
        from translation import routes as r
        from unittest.mock import patch
        items = [{"lang": lang, "title": title} for lang, title in [("en", "a"), ("en", "a"), ("fr", "b"), ("ko", "c")]]
        with patch.object(r.NEWS, "get", return_value=items), patch.object(r, "_tr_cache", return_value={"b": "비"}), \
             patch.object(r, "settings", return_value={}), patch.object(r, "_tr_configured", return_value=[]):
            self.assertEqual(r.translation_progress()["pending"], 1)
            self.assertFalse(r.request_translation()["ok"])


class TranslationStatusTests(unittest.TestCase):
    def test_status(self):
        from translation import status as s
        from unittest.mock import patch
        with patch.object(s, "_tr_configured", return_value=["engine"]), patch.object(s, "_tr_cache", return_value={"a": "b"}), \
             patch.object(s, "claude_tr", None), patch.dict(s.TR, giveup={"a": 1010, "b": 900}, skip={"engine": 1100}), \
             patch.dict(s.TR_ALWAYS, last=930, waiting=7, sent=2):
            data = s.translation_status(1000, {"translate_always": True})
            self.assertEqual(data["번역"]["gave_up_1h"], 1)
            self.assertEqual(data["번역"]["engines"], ["engine (쉬는 중)"])
            self.assertEqual(data["상시번역"], {"enabled": True, "last_run_sec": 70, "waiting": 7, "batches_sent": 2})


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


class TranslationQueueTests(unittest.TestCase):
    def test_queue(self):
        from translation.queue import pending_titles
        titles=["a","b","b","c","d","e","f"]
        params=titles,{"c":"x"},{"a":101,"b":100},{"d":50}
        self.assertEqual(pending_titles(*params,False,100,2),["b","d"])
        self.assertEqual(pending_titles(*params,True,100,2),["b","e"])
        self.assertEqual(pending_titles(*params,True,100,0),[])


class TranslationTokensTests(unittest.TestCase):
    def test_tokens(self):
        from translation.tokens import TR_NOWORDS
        value="one @sample #topic www.example.org/path two"
        self.assertEqual(TR_NOWORDS.sub("",value).split(),["one","two"])


class TranslationLocalTitlesTests(unittest.TestCase):
    def test_local_titles(self):
        from translation.local_titles import keep_local
        from translation.links import TR_LINK_KO
        link="https"+"://example.org"
        out={}
        self.assertEqual(keep_local(["한국어","123","@sample #tag",link,"see "+link,"뉴스 Test"],out),["see "+link,"뉴스 Test"])
        self.assertEqual(out,{"한국어":"한국어","123":"123","@sample #tag":"@sample #tag",link:TR_LINK_KO})


class TranslationTitleSourcesTests(unittest.TestCase):
    def test_title_sources(self):
        from translation import title_sources as m
        from unittest.mock import patch
        news=[dict(title="market",lang="en",id=1),dict(title="other",lang="de",id=2)]
        with patch.dict(m.NEWS_ALL,items=[]),patch.dict(m.NEWS_SCOPE,core={1}),patch.object(m.NEWS,"data",news),patch.object(m.SOCIAL,"data",[dict(title="other",lang="fr")]):
            self.assertEqual(m.title_sources(),({"market":"en","other":"fr"},{"market"},{"other"}))
            m.NEWS_ALL["items"]=[dict(title="all",lang="es")]
            self.assertEqual(m.title_sources()[0],{"all":"es","other":"fr"})


class TranslationAudienceTests(unittest.TestCase):
    def test_audience(self):
        from translation.audience import audience_tools
        from translation.prompts import TR_PROMPT, TR_PROMPT_SOCIAL
        prompt,split=audience_tools({"post","reply"})
        groups=split(["post","one","two","reply"])
        self.assertEqual(groups,[["one","two"],["post","reply"]])
        self.assertEqual([prompt(g) for g in groups],[TR_PROMPT,TR_PROMPT_SOCIAL])
        self.assertEqual(split([]),[])


class TranslationProvidersTests(unittest.TestCase):
    def test_providers(self):
        from translation import providers as m
        from unittest.mock import patch
        langs={"a":"fr"}
        with patch.object(m.secret_vault,"get_secret",return_value="sample") as lookup,patch.object(m,"_translate_gas") as single,patch.object(m,"_translate_gas_mixed") as mixed,patch.object(m,"_translate_gemini") as other:
            call=m.providers({"gemini_model":"custom"},langs)
            lookup.assert_not_called()
            call["apps-script"](["a"],"fr","test")
            single.assert_called_once_with(["a"],"sample","fr")
            call["apps-script"](["a"],None,"test")
            mixed.assert_called_once_with(["a"],"sample",langs)
            call["gemini"](["a"],None,"test")
            other.assert_called_once_with(["a"],"sample","custom","test")
            self.assertEqual(lookup.call_count,3)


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


class TranslationFallbackBatchesTests(unittest.TestCase):
    def test_fallback_batches(self):
        from translation.fallback_batches import fallback_batches
        from translation.audience import audience_tools
        _,split=audience_tools({"b"})
        args=["a","b","c","d"],split,{"a":"fr","b":"en","c":"fr"}
        self.assertEqual(fallback_batches(["gemini"],*args),[(None,["a","c","d"]),(None,["b"])])
        self.assertEqual(fallback_batches(["apps-script"],*args),[("fr",["a","c"]),("en",["d"]),("en",["b"])])
        self.assertEqual(fallback_batches([],[],split,{}),[])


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


class TranslationContextTests(unittest.TestCase):
    def test_context(self):
        from translation import context as m
        from unittest.mock import patch
        with patch.object(m,"title_sources",return_value=({"a":"fr"},{"news"},{"post"})) as titles,patch.object(m,"providers") as providers:
            c=m.prepare_pass({"sample":True})
            self.assertEqual(c.market_titles,{"news"})
            self.assertEqual(c.split(["post","news"]),[["news"],["post"]])
            self.assertNotEqual(c.prompt_of(["post"]),c.prompt_of(["news"]))
            self.assertIs(c.call,providers.return_value)
            providers.assert_called_once_with(c.conf,c.lang_of)
            titles.assert_called_once()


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


class TranslationClaudeBatchTests(unittest.TestCase):
    def test_claude_batch(self):
        from translation import claude_batch as m
        from unittest.mock import patch
        from types import SimpleNamespace
        ctx=SimpleNamespace(conf={},lang_of={},market_titles=set(),prompt_of=lambda chunk:"test")
        rows=["a"]
        def rejected(*args,**kw):
            kw["fails"].add(0)
            return [None]
        with patch.dict(m.TR,skip={"claude":200}),patch.object(m.time,"time",return_value=100),patch.object(m,"claude_tr") as engine:
            self.assertEqual(m.translate_chunk(rows,ctx),(rows,None,None,set()))
            engine.translate.assert_not_called()
            m.TR["skip"].clear()
            engine.translate.side_effect=rejected
            self.assertEqual(m.translate_chunk(rows,ctx),(rows,[None],None,{0}))
            engine.translate.side_effect=ValueError()
            fail=m.translate_chunk(rows,ctx)
            self.assertIsInstance(fail[2],ValueError)
            self.assertEqual(fail[3],set())


class TranslationClaudeResponseTests(unittest.TestCase):
    def test_claude_response(self):
        from translation import claude_response as m
        from unittest.mock import patch
        rows=["a","b","c"]
        no,new,cache={},{},{}
        with patch.object(m.time,"time",return_value=10),patch.object(m,"_tr_fail") as fail,patch("translation.accepted._tr_ok"):
            self.assertEqual(m.handle_response(rows,None,ValueError(),set(),no,new,cache),rows)
            fail.assert_called_once()
            self.assertEqual(m.handle_response(rows,[1],None,set(),no,new,cache),rows)
            self.assertEqual(m.handle_response(rows,[" 결과 ",None,""],None,{1},no,new,cache),["b","c"])
            self.assertEqual(no,{"b":10})
            self.assertEqual(new,{"a":"결과"})
            self.assertEqual(cache,new)


class TranslationCapacityTests(unittest.TestCase):
    def test_capacity(self):
        from translation import capacity as m
        from unittest.mock import patch
        with patch.object(m,"TR_CLAUDE_NO_MAX",2):
            rows={"b":2,"c":3,"a":1}
            m.limit_rejections(rows)
            self.assertEqual(rows,{"b":2,"c":3})
            m.limit_rejections(rows)
            self.assertEqual(len(rows),2)


class TranslationClaudePassTests(unittest.TestCase):
    def test_claude_pass(self):
        from translation import claude_pass as m
        from unittest.mock import patch
        from types import SimpleNamespace
        ctx=SimpleNamespace(conf={},lang_of={},split=lambda keys:[[k] for k in keys])
        def batch(chunk,context):
            return chunk,([None] if chunk[0]=="b" else ["결과"]),None,set()
        with patch.object(m,"claude_tr") as engine,patch.object(m,"translate_chunk",side_effect=batch),patch("translation.accepted._tr_ok"):
            engine.route.return_value=(["a","b"],["c"])
            no,new,cache={"d":10},{},{}
            left=m.run_claude(["a","b","c","d"],ctx,no,new,cache)
            engine.route.assert_called_once_with(["a","b","c"],ctx.conf,ctx.lang_of)
            self.assertEqual((left,new,cache),(["c","d","b"],{"a":"결과"},{"a":"결과"}))


class TranslationFallbackTests(unittest.TestCase):
    def test_fallback(self):
        from translation import fallback as m
        from unittest.mock import patch,Mock
        from types import SimpleNamespace
        first=Mock(return_value=["결과",None])
        second=Mock(return_value=["둘"])
        ctx=SimpleNamespace(conf={},prompt_of=lambda chunk:"test",lang_of={},call={"one":first,"two":second})
        with patch.object(m,"_tr_ready",return_value=["claude","one","two"]),patch.object(m,"_tr_fail") as fail,patch("translation.accepted._tr_ok"):
            new,cache={},{}
            self.assertEqual(m.translate_batch("fr",["a","b"],ctx,new,cache),(True,[]))
            self.assertEqual(new,{"a":"결과","b":"둘"})
            self.assertEqual(cache,new)
            second.assert_called_once_with(["b"],"fr","test")
            first.return_value=[]
            second.return_value=[None]
            self.assertEqual(m.translate_batch(None,["other"],ctx,{},{}),(False,["other"]))
            fail.assert_called_once()
            self.assertIsInstance(fail.call_args.args[1],RuntimeError)


class TranslationFallbackPassTests(unittest.TestCase):
    def test_fallback_pass(self):
        from translation import fallback_pass as m
        from unittest.mock import patch
        from types import SimpleNamespace
        ctx=SimpleNamespace(conf={},lang_of={},split=lambda ts:[[t] for t in ts])
        giveup={}
        with patch.object(m,"_tr_ready",return_value=["gemini"]),patch.object(m,"translate_batch",side_effect=[(True,[]),(False,["b"])]) as translate,patch.object(m.time,"time",return_value=100),patch.object(m.time,"sleep") as pause:
            m.run_fallback(["a","b","c"],ctx,giveup,{},{})
            self.assertEqual(giveup,{"b":3700})
            self.assertEqual(translate.call_count,2)
            pause.assert_called_once_with(1)
