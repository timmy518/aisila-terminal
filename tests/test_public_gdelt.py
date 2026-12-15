from unittest import TestCase
from unittest.mock import patch
from public_sources import gdelt
from public_sources.errors import SourceError


class TopicVolumeTests(TestCase):
    def read(self, *rows):
        with patch.object(gdelt, "fetch_json", return_value={"timeline":[{"data":list(rows)}]}) as call:
            result = gdelt.lookup("inflation", "")
            self.assertEqual(call.call_args.kwargs["params"]["mode"], "timelinevolraw")
            return result["records"]

    def test_volume_does_not_count_empty_base_as_zero(self):
        obs = {"value":0,"date":"20250401T000000Z","norm":0}
        zero = {**obs,"date":"20250402T000000Z","norm":2}
        pos = {**zero,"date":"20250403T000000Z","value":1.0}
        rows = self.read(obs,zero,pos,{**pos,"date":"99991231T000000Z"})
        self.assertEqual([r["value"] for r in rows], [1,0,None])
        self.assertEqual(rows[0]["fields"]["언급 비율"],"50.00000%")

    def test_bad_daily_value(self):
        point = {"date":"20250401T000000Z","norm":1,"value":0}
        for change in ({"value":2},{"norm":False},{"value":0.5},{"date":"20250401T030000Z"},{}):
            with self.assertRaises(SourceError):
                self.read(point,{**point,**change})

    def test_slow_rate_limit_is_reported_as_a_limit(self):
        from public_sources import transport
        with patch.object(transport,"HTTPSConnection") as conn:
            conn.return_value.getresponse.return_value.__enter__.return_value.status=429
            with self.assertRaisesRegex(SourceError,"limit"):
                gdelt.lookup("drought","")
            self.assertEqual(conn.call_args.kwargs["timeout"],18)
            self.assertEqual(conn.return_value.request.call_count,1)
            conn.return_value.close.assert_called_once()
