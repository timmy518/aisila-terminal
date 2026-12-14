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

    def test_dates(self):
        from translation_numbers.dates import date_or_time_matches as matches
        self.assertTrue(matches("2026", "en", [2026], [10], {10}, False, False))
        self.assertFalse(matches("2026", "en", [2026], [2027], {2027}, True, False))
        self.assertTrue(matches("1405", "fa", [1405], [2026], {2026}, True, False))
        self.assertFalse(matches("1405", "fa", [1405], [1404], {1404}, False, False))
        self.assertTrue(matches("20", "en", [20], [8], {8}, False, True))
        self.assertTrue(matches("27.10", "it", [27.1], [10, 27], {10, 27}, False, False))
