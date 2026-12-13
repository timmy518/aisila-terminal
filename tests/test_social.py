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


class SocialBlueskyTests(unittest.TestCase):
    def test_bluesky(self):
        from social.bluesky import _bsky_text, _bsky_handle
        from social.platforms import BSKY
        self.assertEqual(_bsky_handle(BSKY + "user/post/1"), "user")
        example = "가 abc..."
        uri = "sample.org/full"
        idx = {"byteStart": len("가 ".encode()), "byteEnd": len(example.encode())}
        data = {"text": example, "facets": [{"features": [{"$type": "facet#link", "uri": uri}], "index": idx}],
                "embed": {"$type": "app.bsky.embed.external", "external": {"uri": uri}}}
        self.assertEqual(_bsky_text(data), "가 " + uri)


class SocialIdentityTests(unittest.TestCase):
    def test_identity(self):
        import tempfile, json
        from unittest.mock import patch
        from pathlib import Path
        from social import identity as db
        with tempfile.TemporaryDirectory() as tmp, patch.dict(db.BSKY_DID, clear=True):
            file = Path(tmp, "test.json")
            with patch.object(db, "BSKY_DID_FILE", str(file)):
                db._bsky_did_keep("test", "new")
                self.assertEqual(json.loads(file.read_text(encoding="utf-8")), {"test": "new"})
                with patch.object(db.os, "replace") as write:
                    db._bsky_did_keep("test", "new")
                    write.assert_not_called()
