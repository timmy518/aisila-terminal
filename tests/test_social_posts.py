import unittest


class SocialPlatformsTests(unittest.TestCase):
    def test_platforms(self):
        from social.platforms import BSKY, TG, TRUTH
        from urllib.parse import urlparse
        self.assertEqual([urlparse(v).hostname for v in (BSKY, TG, TRUTH)], ["bsky.app", "t.me", "truthsocial.com"])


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


class SocialPostsTests(unittest.TestCase):
    def test_posts(self):
        from social import posts as p
        from unittest.mock import Mock
        res = Mock()
        res.json.return_value = {"feed": [{"post": {"uri": "at://id/app.bsky.feed.post/a", "author": {"labels": [{"val": "!no-unauthenticated"}]}}}]}
        with self.assertRaises(p.SocialNoAuth):
            p._social_posts(p.BSKY, res)
        res.json.return_value = [{"reblog": {"content": "example"}, "url": "link", "created_at": "time"}]
        self.assertEqual(p._social_posts(p.TRUTH, res), [("↻ example", "link", "time")])
        res.content = b"<rss><item><description>X</description><link>Y</link></item></rss>"
        self.assertEqual(p._social_posts("rss", res), [("X", "Y", "")])


class SocialBskyPostsTests(unittest.TestCase):
    def test_bsky_posts(self):
        from social import bsky_posts as m
        from unittest.mock import Mock,patch
        res=Mock()
        post=dict(uri="at://example/app.bsky.feed.post/id",author={"did":"sample","handle":"writer"},record=dict(text="one",createdAt="when"))
        res.json.return_value={"feed":[{"post":post,"reason":"repost"},{"post":post}]}
        with patch.object(m,"_bsky_did_keep") as keep:
            self.assertEqual(m.bluesky_posts(m.BSKY+"test/rss",res),[("one",m.BSKY+"writer/post/id","when")])
            keep.assert_called_once_with("test","sample")
            post["author"]["labels"]=[{"val":"!no-unauthenticated"}]
            with self.assertRaises(m.SocialNoAuth):
                m.bluesky_posts(m.BSKY+"test/rss",res)


class SocialTruthPostsTests(unittest.TestCase):
    def test_truth_posts(self):
        from social.truth_posts import truth_posts
        from unittest.mock import Mock
        res=Mock()
        res.json.return_value=[dict(reblog={"url":"original","content":"<b>text</b>"},url="repost",created_at="now"),dict(media_attachments=[{}],url="photo")]
        self.assertEqual(truth_posts(res),[("↻ text","repost","now"),("(사진·영상)","photo","")])


class SocialXmlPostsTests(unittest.TestCase):
    def test_xml_posts(self):
        from social.xml_posts import xml_posts
        self.assertEqual(xml_posts(b"<rss><item><title>A</title><link>B</link><pubDate>C</pubDate></item></rss>"),[("A","B","C")])
        body=b'<feed xmlns="test"><entry><summary>text</summary><link href="abc"/><updated>date</updated></entry></feed>'
        self.assertEqual(xml_posts(body),[("text","abc","date")])


class IdentitySnapshotTests(unittest.TestCase):
    def test_local_snapshot_has_no_option_dependency(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from social import identity
        self.assertNotIn("_f", vars(identity))

        with TemporaryDirectory() as directory:
            path = Path(directory) / "ids.json"
            self.assertEqual(identity._read_identities(path), {})
            path.write_text('{"alias":"did:example:1"}', encoding="utf-8")
            self.assertEqual(identity._read_identities(path), {"alias": "did:example:1"})
            path.write_text('[["a","b"],["partial"]]', encoding="utf-8")
            self.assertEqual(identity._read_identities(path), {})


class SocialPostsPublicTests(unittest.TestCase):
    def test_exports(self):
        import social.posts as module
        for name in ["SocialNoAuth", "social_plat"]:
            self.assertIn(name, module.__all__)
            self.assertTrue(hasattr(module, name))
