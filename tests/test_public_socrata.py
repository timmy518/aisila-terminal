from unittest import TestCase
from unittest.mock import patch

from public_sources import socrata
from public_sources.errors import SourceError


class SocrataTests(TestCase):
    def test_only_known_metrics(self):
        with patch.object(socrata,"fetch_json") as get:
            with self.assertRaisesRegex(SourceError,"input"):
                socrata.lookup("other","")
            get.assert_not_called()
            for key, (_,column,_,_) in socrata.COLUMNS.items():
                get.return_value = [{"year":"2020",column:"0","ignored":"sensitive"},{"year":"2019"}]
                out = socrata.lookup(key,"")
                self.assertEqual(out["series"]["frequency"],"Y")
                self.assertEqual([r["value"] for r in out["records"]],[0,None])
                self.assertNotIn("sensitive",str(out))
                self.assertEqual(get.call_args.args,("nyc","/resource/ia2d-e54m.json"))
                self.assertEqual(get.call_args.kwargs["params"]["$select"],"year,"+column)

    def test_reject_dates_and_query_errors(self):
        for raw in [{"error":"invalid"}, [{"year":".."}], [{"year":"2000","new_york_city_population":"nan"}]]:
            with patch.object(socrata,"fetch_json",return_value=raw):
                with self.assertRaisesRegex(SourceError,"format"):
                    socrata.lookup("population","")
