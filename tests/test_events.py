import unittest


class EventsTitlesTests(unittest.TestCase):
    def test_titles(self):
        from events.titles import _cal_title
        self.assertEqual(_cal_title("Unemployment Rate"), "실업률")
        self.assertEqual(_cal_title("Unemployment Rate y/y"), "실업률 전년비")
        self.assertEqual(_cal_title("Other q/q"), "Other q/q")
