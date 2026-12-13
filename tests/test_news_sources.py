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

    def test_international(self):
        from news.sources import international as feeds
        self.check_rows([
            *feeds.WORLD_NEWS,
            *feeds.NEWS_SEARCH,
            *feeds.WORLD_SECTIONS,
        ])

    def test_culture(self):
        from news.sources import culture as feeds
        self.check_rows([
            *feeds.KOREAN_CULTURE,
            *feeds.KOREAN_SPORTS,
            *feeds.WORLD_CULTURE,
        ])

    def test_regional(self):
        from news.sources import regional as feeds
        self.check_rows([
            *feeds.ASIA_PACIFIC,
            *feeds.MIDDLE_EAST_EUROPE,
            *feeds.AMERICAS_AFRICA,
            *feeds.SOUTH_EAST_ASIA,
        ])

    def test_institutions(self):
        from news.sources import institutions as feeds
        self.check_rows([
            *feeds.POLICY_TRANSPORT,
            *feeds.MARITIME,
            *feeds.INSTITUTIONS,
            *feeds.AVIATION_ENERGY,
            *feeds.PUBLIC_SOURCES,
        ])

    def test_editions(self):
        from news.sources import editions as feeds
        self.check_rows([
            *feeds.KOREA_WATCH,
            *feeds.NEWS_TOPICS,
            *feeds.TOPIC_SEARCH,
            *feeds.EDITION_SEARCH,
            *feeds.TOPIC_CHANNELS,
            *feeds.TOPIC_EDITIONS,
        ])

    def test_broadcast(self):
        from news.sources import broadcast as feeds
        self.check_rows([
            *feeds.BROADCAST_NEWS,
            *feeds.WIRE_SERVICES,
            *feeds.INTERNATIONAL_RADIO,
            *feeds.PUBLIC_BROADCASTS,
        ])

    def test_asia(self):
        from news.sources import asia as feeds
        self.check_rows([
            *feeds.ASIA_NEWS,
            *feeds.ASIA_SECTIONS,
            *feeds.ASIA_LOCAL,
        ])

    def test_europe(self):
        from news.sources import europe as feeds
        self.check_rows([
            *feeds.EUROPE_NEWS,
            *feeds.EUROPE_SECTIONS,
            *feeds.EUROPE_LOCAL,
        ])

    def test_overseas(self):
        from news.sources import overseas as feeds
        self.check_rows([
            *feeds.OVERSEAS_NEWS,
            *feeds.OVERSEAS_SECTIONS,
            *feeds.OVERSEAS_LOCAL,
            *feeds.AFRICA_AMERICAS,
            *feeds.RESTORED_SOURCES,
        ])

    def test_policy(self):
        from news.sources import policy as feeds
        self.check_rows([
            *feeds.POLICY_NEWS,
        ])

    def test_specialties(self):
        from news.sources import specialties as feeds
        self.check_rows([
            *feeds.ECONOMY,
            *feeds.TECH_SCIENCE,
            *feeds.ENVIRONMENT_HEALTH,
            *feeds.SOCIETY_CULTURE,
        ])
