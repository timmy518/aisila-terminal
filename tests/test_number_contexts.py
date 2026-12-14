"""Context-sensitive dates, quantities and number suffixes."""
import unittest


class ContextTests(unittest.TestCase):

    def test_clock(self):
        from translation_numbers.clock import is_clock_component
        for text, offset in [("at 19:00", 3), ("19:00", 3), ("21h30", 0), ("9h", 0)]:
            self.assertTrue(is_clock_component(text, offset))
        for text in ("20", "19hike", "19:2"):
            self.assertFalse(is_clock_component(text, 0))
