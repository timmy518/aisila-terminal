from unittest import TestCase
from unittest.mock import patch
from public_sources import charities
from public_sources.errors import SourceError


class OrganizationTests(TestCase):
    def test_full_ein_and_extracts(self):
        org = {"name":"Sample Charity","ein":10000001,"state":"NY","address":"excluded"}
        with patch.object(charities,"fetch_json",return_value={"organizations":[org]}) as read:
            r = charities.lookup("Sample","")
            self.assertNotIn("excluded",str(r))
            self.assertEqual(r["records"][0]["entityId"],"010000001")
            self.assertEqual(read.call_args.kwargs["params"],{"q":"Sample"})
        doc={"organization":org,"filings_with_data":[{"tax_prd":202212,"totrevenue":0,"totassetsend":1234}]}
        with patch.object(charities,"fetch_json",return_value=doc):
            report = charities.lookup("01-0000001","")["records"][0]
            self.assertEqual(report["date"],"2022-12")
            self.assertEqual(report["fields"]["총수입"],"0 USD")
            self.assertEqual(report["fields"]["기능별 총지출"],"미공시")
            self.assertNotIn("excluded",str(report))
            with self.assertRaisesRegex(SourceError,"format"):
                charities.lookup("123456789","")
