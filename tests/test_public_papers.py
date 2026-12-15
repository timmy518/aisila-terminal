from unittest import TestCase
from unittest.mock import patch
from public_sources import papers, service
from public_sources.errors import SourceError


class PublicationTests(TestCase):
    def test_title_and_identifier(self):
        row = {"DOI":"10.1234/sample","title":["Public statistics"],"published":{"date-parts":[[2020,4]]},
               "container-title":["Journal"],"author":"omitted","is-referenced-by-count":0}
        with patch.object(papers,"fetch_json",return_value={"message":{"items":[row, {**row,"DOI":"other"}]}}) as get:
            out=papers.crossref("public statistics","")
            self.assertEqual(len(out["records"]),1)
            self.assertEqual(out["records"][0]["date"],"2020-04")
            self.assertIn("query.title",get.call_args.kwargs["params"])
            self.assertNotIn("omitted",str(out))
            papers.crossref(row["DOI"],"")
            self.assertEqual(get.call_args.kwargs["params"]["filter"],"doi:"+row["DOI"])
        for bad in ["http://other.org/","author@example", "https://doi.org/10.1234/sample"]:
            with self.assertRaisesRegex(SourceError,"input"):
                service.resolve("crossref",bad)
