from unittest import TestCase
from unittest.mock import patch
from public_sources import airports
from public_sources.errors import SourceError


class AirportTests(TestCase):
    def test_previous_day_count_only(self):
        with patch.object(airports, "fetch_json", return_value={"record_count":0,"data":[{"item":"ignored"}]}) as get:
            result=airports.counts("ICN","test input")
            self.assertEqual(get.call_args.args,("fr24","/api/flight-summary/count"))
            params=get.call_args.kwargs["params"]
            self.assertEqual(set(params),{"airports","flight_datetime_from","flight_datetime_to"})
            self.assertEqual(params["airports"],"both:ICN")
            self.assertNotIn("ignored",str(result))
            self.assertNotIn("test input",str(result))
            self.assertEqual(result["records"][0]["fields"]["운항 요약 건수"],0)
            with self.assertRaisesRegex(SourceError,"input"):
                airports.counts("XXX","test input")
            get.assert_called_once()
        with patch.object(airports,"fetch_json",return_value={"data":[]}):
            with self.assertRaisesRegex(SourceError,"format"):
                airports.counts("JFK","test input")


    def test_aeroapi_reason_text_only(self):
        reply = {"airport":"RKSI","category":"weather","color":"yellow","delay_secs":3000,
                 "reasons":[{"reason":"Rain","delay_secs":3000}]}
        with patch.object(airports,"fetch_json",return_value=reply) as read:
            result=airports.delays("ICN","test input")
            self.assertEqual(read.call_args.args,("aeroapi","/aeroapi/airports/RKSI/delays"))
            self.assertIn("Rain",str(result))
            self.assertNotIn("3000",str(result))
            self.assertNotIn("test input",str(result))
            with self.assertRaisesRegex(SourceError,"format"):
                airports.delays("JFK","test input")
