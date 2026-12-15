from unittest import TestCase
from unittest.mock import patch
from public_sources import ted
from public_sources.errors import SourceError


class ProcurementTests(TestCase):
    @patch.object(ted,"fetch_json")
    def test_one_public_tender(self,read):
        item={"publication-number":"123456-2025","classification-cpv":["71000000","71000000","71600000"],
              "publication-date":"2025-02-25+01:00","notice-title":{"deu":"B","eng":"A"},
              "form-type":"competition","unknown":"excluded"}
        read.return_value={"notices":[item],"timedOut":False}
        row=ted.lookup("123456-2025","")["records"][0]
        self.assertEqual((row["date"],row["title"]),("2025-02-25","A"))
        self.assertEqual(row["fields"]["CPV 분류 (최대 12개)"],"71000000, 71600000")
        self.assertNotIn("excluded",str(row))
        self.assertEqual(read.call_args.kwargs["post"]["limit"],1)
        with self.assertRaises(SourceError):
            ted.lookup("123457-2025","")
        read.reset_mock()
        for value in ("0-2026","1-2021 OR 2","1/2025"):
            with self.assertRaises(SourceError):
                ted.lookup(value,"")
        read.assert_not_called()
