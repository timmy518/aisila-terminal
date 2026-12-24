from unittest import TestCase
from unittest.mock import patch
from public_sources import datagov
from public_sources.errors import SourceError


class CatalogReaderTests(TestCase):
    def test_public_metadata_only(self):
        doc = {"title":"Budget tables", "publisher":{"name":"Example Agency"}, "accessLevel":"public",
               "last_harvested_date":"2026-01-01T10:20:00Z", "landingPage":"https://example.org/private",
               "contactPoint":{"name":"private"}}
        obj = {"results":[doc,{**doc,"accessLevel":"restricted public"},{**doc,"slug":"budget-2026"}]}
        with patch.object(datagov,"fetch_json",return_value=obj) as call:
            result = datagov.lookup("public budget","test input")
            self.assertEqual(call.call_args.kwargs["auth"],{"X-Api-Key":"test input"})
            self.assertEqual(len(result["records"]),2)
            self.assertNotIn("private",str(result))
            self.assertNotIn("test input",str(result))
            first, second = result["records"]
            self.assertEqual(first["fields"]["발행기관"],"Example Agency")
            self.assertEqual(first["date"],"2026-01-01")
            self.assertIn("?q=Budget+tables",first["url"])
            self.assertTrue(second["url"].endswith("/budget-2026"))

    def test_reject_wrong_shape(self):
        with patch.object(datagov,"fetch_json",return_value={"results":"invalid"}):
            with self.assertRaisesRegex(SourceError,"format"):
                datagov.lookup("public","test input")
