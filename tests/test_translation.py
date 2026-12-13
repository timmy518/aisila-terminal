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
