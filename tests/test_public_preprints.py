from unittest import TestCase
from unittest.mock import patch
from public_sources import preprints
from public_sources.errors import SourceError

FEED=b"""<feed xmlns="http://www.w3.org/2005/Atom"><entry>
<id>http://arxiv.org/abs/2401.12345v2</id>
<title>Example</title><summary>omitted</summary>
<published>2024-01-24T12:00:00Z</published><updated>2024-03-05T13:31:00Z</updated>
</entry></feed>"""


class PreprintTests(TestCase):
    def test_version_integrity(self):
        with patch.object(preprints, "fetch", return_value=FEED):
            out=preprints.lookup("2401.12345","")
            self.assertEqual(out["records"][0]["date"],"2024-03-05")
            self.assertEqual(out["records"][0]["fields"]["최초 제출일"],"2024-01-24")
            self.assertNotIn("omitted",str(out))
            with self.assertRaisesRegex(SourceError,"format"):
                preprints.lookup("2401.12345v1","")
            with self.assertRaisesRegex(SourceError,"input"):
                preprints.lookup("2401.12345,2401.12346","")
        with patch.object(preprints,"fetch",return_value=b"<!DOCTYPE feed>"+FEED):
            with self.assertRaisesRegex(SourceError,"format"):
                preprints.lookup("2401.12345","")
