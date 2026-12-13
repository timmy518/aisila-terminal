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
