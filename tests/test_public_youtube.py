from unittest import TestCase
from unittest.mock import patch

from public_sources import youtube as api, service
from public_sources.errors import SourceError


class YouTubeTests(TestCase):
    def setUp(self):
        self.video="v"*11
        self.channel="UC"+"c"*22
        self.snippet=dict(title="공개 발표",publishedAt="2026-11-03T10:00:00+09:00",
                          channelId=self.channel, description="ignored")
        self.item=dict(id=self.video, status={"privacyStatus":"public"},snippet=self.snippet)

    def test_public_data_only(self):
        with patch.object(api,"fetch_json",return_value={"items":[self.item]}) as read:
            data=api.video(self.video,"test input")
            self.assertNotIn("ignored",str(data))
            self.assertEqual(data["records"][0]["date"],"2026-11-03T01:00:00+00:00")
            self.assertEqual(read.call_args.kwargs["params"]["id"],self.video)
            self.assertNotIn("test input",str(read.call_args.kwargs["params"]))
            self.item.update(id=self.channel)
            self.assertTrue(api.channel(self.channel,"test input")["records"][0]["url"].endswith(self.channel))

    def test_no_lists_private_or_unlisted_media(self):
        for status in ["private","unlisted",None]:
            self.item.update(status={"privacyStatus":status})
            with patch.object(api,"fetch_json",return_value={"items":[self.item]}):
                with self.assertRaisesRegex(SourceError,"missing"):
                    api.video(self.video,"")
        with self.assertRaisesRegex(SourceError,"input"):
            service.resolve("youtube",self.video+","+self.video)
        with self.assertRaisesRegex(SourceError,"input"):
            service.resolve("channel","@example")
