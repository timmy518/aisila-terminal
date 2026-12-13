"""Catalog entries are evaluated without sending a single request."""
import unittest


class SourceCatalogTests(unittest.TestCase):
    def check_rows(self, rows):
        self.assertTrue(rows)
        for source, url, language, category, interval in rows:
            self.assertTrue(url.startswith(("http:", "https:")))
            self.assertTrue(language)
            self.assertTrue(category)
            self.assertGreater(interval, 0)
            self.assertTrue(source is None or isinstance(source, str))

    def test_domestic(self):
        from news.sources import domestic as feeds
        self.check_rows([
            *feeds.KOREAN_NEWS,
            *feeds.KOREAN_SITEMAPS,
            *feeds.KOREAN_SPECIALTIES,
            *feeds.KOREAN_SECTIONS,
        ])

    def test_markets(self):
        from news.sources import markets as feeds
        self.check_rows([
            *feeds.BUSINESS,
            *feeds.DIGITAL_ASSETS,
            *feeds.FINANCE,
        ])
