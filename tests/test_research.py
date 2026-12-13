import unittest


class ResearchSymbolsTests(unittest.TestCase):
    def test_symbols(self):
        from fastapi import HTTPException
        from research.symbols import clean_symbol
        self.assertEqual(clean_symbol(" brk/b "), "BRK-B")
        with self.assertRaises(HTTPException) as caught:
            clean_symbol("")
        self.assertEqual(caught.exception.status_code, 400)


class ResearchCacheTests(unittest.TestCase):
    def test_cache(self):
        from unittest.mock import Mock, patch
        from research.cache import stock_cached, STOCK_CACHE
        with patch.dict(STOCK_CACHE, {}, clear=True):
            load = Mock(side_effect=[1, 2])
            self.assertEqual(stock_cached("A", "X", load, 300), 1)
            self.assertEqual(stock_cached("A", "X", load, 300), 1)
            self.assertEqual(stock_cached("B", "X", load, 300), 2)
            self.assertEqual(load.call_count, 2)
