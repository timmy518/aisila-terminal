from unittest import TestCase
from unittest.mock import patch

from public_sources import factcheck


class ReviewTests(TestCase):
    def test_no_claimants_or_unchecked_redirects(self):
        review = {"publisher":{"name":"Agency"}, "textualRating":"Needs context",
                  "title":"Public review", "languageCode":"en","url":"https://news.example.org/report"}
        claim = {"claimant":"private", "claimReview":[review,review], "claimDate":"2026-06-01T00:00:00Z"}
        with patch.object(factcheck,"fetch_json",return_value={"claims":[claim]}) as read:
            data = factcheck.lookup("GDP estimates","test input")
            self.assertEqual(len(data["records"]),1)
            self.assertNotIn("private",str(data))
            self.assertEqual(data["records"][0]["fields"]["매체의 평가"],"Needs context")
            self.assertEqual(read.call_args.args[1],"/v1alpha1/claims:search")
        for url in ["https://example.org/?test=1","https://@example.org/","javascript:alert(1)",
                    "https://example.org/../file","https://example.org/\\"]:
            self.assertFalse(factcheck._article(url))
