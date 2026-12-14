from unittest import TestCase
from unittest.mock import patch
from public_sources import chain
from public_sources.errors import SourceError


class AggregateTests(TestCase):
    def test_fixed_scope_only(self):
        payload={"status":"1","result":{"LastBlock":"456","SafeGasPrice":"0","FastGasPrice":"2.00",
                                      "ProposeGasPrice":"1","suggestBaseFee":"0.8","gasUsedRatio":"0.4,0.8"}}
        with patch.object(chain,"fetch_json",return_value=payload) as read:
            with self.assertRaisesRegex(SourceError,"input"):
                chain.lookup("address","test input")
            read.assert_not_called()
            result=chain.lookup("gas","test input")
            self.assertEqual(read.call_args.kwargs["params"]["action"],"gasoracle")
            self.assertNotIn("address",read.call_args.kwargs["params"])
            self.assertNotIn("test input",str(result))
            self.assertEqual(result["records"][0]["fields"]["최근 블록 사용 비율"],"40.0% · 80.0%")
        with patch.object(chain,"fetch_json",return_value={"status":"0","result":"rate limit reached"}):
            with self.assertRaisesRegex(SourceError,"limit"):
                chain.lookup("gas","")
