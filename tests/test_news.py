import unittest


class NewsHeadlinesTests(unittest.TestCase):
    def test_headlines(self):
        from news.headlines import clean_title
        self.assertEqual(clean_title("<속보>  <b>A</b> &amp;amp;  B"), "<속보> A & B")
        self.assertEqual(clean_title(None), "")


class NewsScriptsTests(unittest.TestCase):
    def test_scripts(self):
        from news.scripts import foreign_script
        self.assertTrue(foreign_script("日本銀行"))
        self.assertFalse(foreign_script("日本銀行 발표"))
        self.assertFalse(foreign_script("Q3 results"))
