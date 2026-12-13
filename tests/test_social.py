import unittest


class SocialPlatformsTests(unittest.TestCase):
    def test_platforms(self):
        from social.platforms import BSKY, TG, TRUTH
        from urllib.parse import urlparse
        self.assertEqual([urlparse(v).hostname for v in (BSKY, TG, TRUTH)], ["bsky.app", "t.me", "truthsocial.com"])


class SocialCatalogTests(unittest.TestCase):
    def test_catalog(self):
        from social.catalog import FEEDS_SOCIAL
        from social.platforms import BSKY, TG, TRUTH
        from pathlib import Path
        import main
        prefixes = [url for _, url, _, _, _ in FEEDS_SOCIAL]
        public = not (Path(main.__file__).parent / "atlas_data/jp_quake/points.json").exists()
        self.assertEqual(sum(s.startswith(BSKY) for s in prefixes), 447)
        self.assertEqual(sum(s.startswith(TRUTH) for s in prefixes), 3)
        self.assertEqual(sum(s.startswith(TG) for s in prefixes), 0 if public else 75)
        self.assertEqual(len(prefixes), 488 if public else 563)


class SocialTextTests(unittest.TestCase):
    def test_text(self):
        from social.text import _social_text
        self.assertEqual(_social_text("<a>A</a><br /> B &amp; C"), "A B & C")
        self.assertEqual(_social_text(None), "")
