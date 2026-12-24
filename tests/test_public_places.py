from unittest import TestCase
from unittest.mock import patch

from public_sources import places, service
from public_sources.errors import SourceError


class PlaceTests(TestCase):
    def test_names_and_aggregates_only(self):
        record = dict(name="서울", fcl="P", geonameId=1, lat="37.5665", lng="126.9780", adminName1="서울특별시")
        raw = {"geonames":[record,{**record,"fcl":"S"},{**record,"lat":"91"}, {**record,"lng":None}]}
        with patch.object(places,"fetch_json",return_value=raw) as get:
            out = places.lookup("서울","test input")
            self.assertEqual(len(out["records"]),1)
            self.assertEqual(out["records"][0]["center"],[126.98,37.57])
            self.assertNotIn("test input",str(out))
            self.assertEqual(get.call_args.kwargs["params"]["featureClass"],"P")
            self.assertIn("GeoNames",out["caption"])

    def test_require_a_place_name_and_limit(self):
        for good in ["서울", "São Paulo", "New York", "St-Jean"]:
            self.assertEqual(service.resolve("places",good).card,"C61-01")
        for bad in ["서울 123", "12.4,34.2", "url://here", "#tag", "8th Avenue"]:
            with self.assertRaisesRegex(SourceError,"input"):
                service.resolve("places",bad)
        with patch.object(places,"fetch_json",return_value={"status":{"value":18,"message":"details"}}):
            with self.assertRaisesRegex(SourceError,"limit"):
                places.lookup("City","test input")
