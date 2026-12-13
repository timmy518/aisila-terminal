import unittest


class NewsHeadlinesTests(unittest.TestCase):
    def test_headlines(self):
        from news.headlines import clean_title
        self.assertEqual(clean_title("<속보>  <b>A</b> &amp;amp;  B"), "<속보> A & B")
        self.assertEqual(clean_title(None), "")
