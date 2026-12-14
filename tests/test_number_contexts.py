"""Context-sensitive dates, quantities and number suffixes."""
import unittest


class ContextTests(unittest.TestCase):

    def test_clock(self):
        from translation_numbers.clock import is_clock_component
        for text, offset in [("at 19:00", 3), ("19:00", 3), ("21h30", 0), ("9h", 0)]:
            self.assertTrue(is_clock_component(text, offset))
        for text in ("20", "19hike", "19:2"):
            self.assertFalse(is_clock_component(text, 0))

    def test_years(self):
        from translation_numbers.years import year_candidates
        for prefix in ("fy", "cy", "’", "‘", "'"):
            self.assertEqual(year_candidates("27", prefix, False, ""), [27, 1927, 2027, 2026])
        self.assertIn(1970, year_candidates("70", "", True, "s"))
        self.assertIsNone(year_candidates("70", "", False, "s"))
        self.assertIsNone(year_candidates("2027", "fy", False, ""))

    def test_word_scale(self):
        from translation_numbers.word_scale import word_scale
        self.assertEqual(word_scale("mil millones", "mil", {"mil": 1e3}, ""), (1e9, True))
        self.assertEqual(word_scale("m", "m", {"m": 1e3}, "$"), (1e3, True))
        self.assertEqual(word_scale("m", "m", {}, "$"), (1e6, True))
        self.assertEqual(word_scale("milionu", "milionu", {"milion": 1e6}, ""), (1e6, True))
        self.assertEqual(word_scale("milletvekili", "milletvekili", {"mille": 1e3}, ""), (1, False))

    def test_suffixes(self):
        from translation_numbers.suffixes import apply_suffix
        self.assertEqual(apply_suffix([100], 1, False, "", True, "m", "m"), ([100, 1e8], True, 1e6))
        self.assertEqual(apply_suffix([22], 1, False, "$", True, "bn", "bn"), ([22e9], True, 1e9))
        self.assertEqual(apply_suffix([3], 1, False, "", False, "m", " m"), ([3], False, 1))
        self.assertEqual(apply_suffix([2], 1000, True, "", True, "m", "m"), ([2000], True, 1000))
