import unittest


class ResearchSymbolsTests(unittest.TestCase):
    def test_symbols(self):
        from fastapi import HTTPException
        from research.symbols import clean_symbol
        self.assertEqual(clean_symbol(" brk/b "), "BRK-B")
        with self.assertRaises(HTTPException) as caught:
            clean_symbol("")
        self.assertEqual(caught.exception.status_code, 400)
