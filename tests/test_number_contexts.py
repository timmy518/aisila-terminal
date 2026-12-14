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
