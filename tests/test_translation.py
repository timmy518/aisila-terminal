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
