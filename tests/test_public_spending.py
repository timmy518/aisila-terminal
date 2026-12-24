from unittest import TestCase
from unittest.mock import patch
from public_sources import spending
from public_sources.errors import SourceError


class SpendingTests(TestCase):
    @patch.dict(spending.TOPICS,{"grants-2025":"A","contracts-2025":"B"})
    @patch.object(spending,"fetch_json")
    def test_corrections_and_missing_years(self,read):
        points=[{"time_period":{"fiscal_year":"2025"},"aggregated_amount":-40.8,"total_outlays":20}]
        read.return_value={"group":"fiscal_year","results":points}
        r=spending.lookup("grants-2025","")
        p=read.call_args.kwargs["post"]
        self.assertEqual(p["filters"]["time_period"][0]["start_date"],"2024-10-01")
        self.assertEqual(p["filters"]["award_type_codes"],["02","03","04","05"])
        self.assertEqual(r["records"][0]["value"],-40.8)
        self.assertEqual(r["records"][0]["date"],"2025-09-30")
        self.assertEqual(r["series"]["frequency"],"Y")
        points[0]["time_period"]["fiscal_year"]="2021"
        with self.assertRaises(SourceError):
            spending.lookup("contracts-2025","")
        self.assertEqual(read.call_args.kwargs["post"]["filters"]["award_type_codes"],list("ABCD"))
        points.clear()
        self.assertIsNone(spending.lookup("contracts-2025","")["records"][0]["value"])
