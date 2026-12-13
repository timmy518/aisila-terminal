import unittest


class SocialPlatformsTests(unittest.TestCase):
    def test_platforms(self):
        from social.platforms import BSKY, TG, TRUTH
        from urllib.parse import urlparse
        self.assertEqual([urlparse(v).hostname for v in (BSKY, TG, TRUTH)], ["bsky.app", "t.me", "truthsocial.com"])
