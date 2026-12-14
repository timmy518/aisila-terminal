import unittest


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


class TranslationFallbackBatchesTests(unittest.TestCase):
    def test_fallback_batches(self):
        from translation.fallback_batches import fallback_batches
        from translation.audience import audience_tools
        _,split=audience_tools({"b"})
        args=["a","b","c","d"],split,{"a":"fr","b":"en","c":"fr"}
        self.assertEqual(fallback_batches(["gemini"],*args),[(None,["a","c","d"]),(None,["b"])])
        self.assertEqual(fallback_batches(["apps-script"],*args),[("fr",["a","c"]),("en",["d"]),("en",["b"])])
        self.assertEqual(fallback_batches([],[],split,{}),[])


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
