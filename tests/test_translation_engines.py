import unittest


class TranslationClaudeTests(unittest.TestCase):
    def test_claude(self):
        from translation.claude import claude_tr
        self.assertIsNotNone(claude_tr)
        self.assertTrue(claude_tr.stopped())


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


class TranslationTokensTests(unittest.TestCase):
    def test_tokens(self):
        from translation.tokens import TR_NOWORDS
        value="one @sample #topic www.example.org/path two"
        self.assertEqual(TR_NOWORDS.sub("",value).split(),["one","two"])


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


class SingleLanguageRequestTests(unittest.TestCase):
    def test_request_payload_and_error(self):
        from unittest.mock import Mock, patch
        from translation import apps_script as service
        response = Mock(status_code=200)
        response.json.return_value = {"translations": ["번역"]}
        with patch.object(service, "_tr_prep", return_value=["prepared"]), \
                patch.object(service.requests, "post", return_value=response) as request:
            for lang, remote in [("he", "iw"), ("zh", "zh-CN"), ("fr", "fr")]:
                self.assertEqual(service._translate_gas(["input"], "example", lang), ["번역"])
                request.assert_called_with("example", json={"texts": ["prepared"], "from": remote, "to": "ko"}, timeout=60)
            response.status_code = 429
            response.text = "untrusted"
            with self.assertRaisesRegex(RuntimeError, "^HTTP 429$"):
                service._translate_gas(["input"], "example")
