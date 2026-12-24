from unittest import TestCase
from unittest.mock import patch

from public_sources import statcan
from public_sources.errors import SourceError
from public_sources.observations import number, series


def reply(**kwargs):
    return [{"status":"SUCCESS","object":{"responseStatusCode":0,"vectorId":41690914,
            "productId":18100006, "frequencyCode":6, "scalarFactorCode":0, "memberUomCode":17,
            "SeriesTitleEn":"All-items", **kwargs}}]


def sample(**kwargs):
    return {"refPer":"2026-04-01", "value":0, "frequencyCode":6, "decimals":1,
            "scalarFactorCode":0, "releaseTime":"2026-05-20T08:30", "statusCode":0,
            "symbolCode":0, "securityLevelCode":0, **kwargs}


class StatisticsTests(TestCase):
    def load(self, *points):
        with patch.object(statcan,"fetch_json",side_effect=[reply(),reply(vectorDataPoint=points)]) as read:
            result = statcan.lookup("41690914", "")
            self.assertEqual(read.call_args.kwargs["post"],[{"vectorId":41690914, "latestN":60}])
            return result

    def test_single_observation_preserves_frequency_and_zero(self):
        data = self.load(sample())
        self.assertEqual(data["series"]["frequency"],"M")
        self.assertEqual(data["records"][0]["value"],0)
        self.assertIn("1810000601", data["records"][0]["url"])

    def test_revisions_and_missing(self):
        data = self.load(sample(),sample(value=2,symbolCode=3,releaseTime="2026-06-01T09:00"),
                         sample(refPer="2026-03-01",statusCode=1),sample(refPer="2026-02-01",securityLevelCode=1))
        self.assertEqual([r["value"] for r in data["records"]],[2,None,None])
        self.assertEqual(data["records"][0]["flag"],"수정")

    def test_no_nonfinite_or_wrong_frequency(self):
        for value in [float("nan"), True, "Infinity", "-1E200"]:
            with self.assertRaises(SourceError):
                number(value)
        for wrong in [{"frequencyCode":9},{"scalarFactorCode":1}]:
            with self.assertRaises(SourceError):
                self.load(sample(**wrong))
        with self.assertRaisesRegex(SourceError,"input"):
            statcan.lookup("0xAB","")

    def test_missing_vector_identity(self):
        with patch.object(statcan,"fetch_json",return_value=reply()):
            with self.assertRaisesRegex(SourceError,"format"):
                statcan.lookup("41690973","")
        with self.assertRaisesRegex(SourceError,"format"):
            series("x","x","%","D",[],None,source="test")
