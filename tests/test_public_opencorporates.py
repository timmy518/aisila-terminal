from unittest import TestCase
from unittest.mock import patch

from public_sources import opencompanies


class CompanyCandidateTests(TestCase):
    def test_skip_officers_and_external_links(self):
        item = {"name":"Sample Ltd","company_number":"SC000012","jurisdiction_code":"gb",
                "officers":[{"name":"omitted"}], "registered_address":"omitted","registry_url":"omitted"}
        data = {"results":{"companies":[{"company":item},{"company":{**item,"jurisdiction_code":"us_ca"}},
                                        {"company":{**item,"company_number":"../../"}}]}}
        with patch.object(opencompanies,"fetch_json",return_value=data) as read:
            out=opencompanies.lookup("Sample Ltd","test input")
            self.assertEqual(len(out["records"]),2)
            self.assertNotIn("omitted",str(out))
            self.assertNotIn("test input",str(out))
            self.assertNotEqual(*[x["key"] for x in out["records"]])
            self.assertEqual(read.call_args.kwargs["params"]["per_page"],10)
