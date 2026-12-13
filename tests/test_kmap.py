import unittest


class KmapValuesTests(unittest.TestCase):
    def test_values(self):
        from kmap.values import _num, INDEXES
        self.assertEqual(INDEXES["k200"][:2], ("KOSPI", 200))
        self.assertEqual(INDEXES["q150"][:2], ("KOSDAQ", 150))
        self.assertEqual([_num(v) for v in [None, "bad", "12.5"]], [0, 0, 12.5])
