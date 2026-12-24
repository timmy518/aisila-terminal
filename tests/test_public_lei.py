from unittest import TestCase
from unittest.mock import patch
from public_sources import lei


class EntityTests(TestCase):
    def test_corporate_metadata(self):
        key="A"*18+"26"
        person={"legalName":{"name":"private"}, "category":"SOLE_PROPRIETOR"}
        org={"legalName":{"name":"Sample Company"}, "jurisdiction":"US-CA", "status":"ACTIVE",
             "legalAddress":{"city":"private"}}
        def entity(item):
            return {"attributes":{"lei":key,"entity":item,"registration":{"status":"LAPSED"}}}
        with patch.object(lei,"fetch_json",return_value={"data":[entity(org), entity(person)]}) as get:
            result = lei.lookup("Sample Company","")
            self.assertEqual(get.call_args.kwargs["params"]["page[size]"],10)
            self.assertEqual(result["records"][0]["fields"]["법인 상태"],"ACTIVE")
            self.assertEqual(result["records"][0]["fields"]["LEI 상태"],"LAPSED")
            self.assertNotIn("private",str(result))
        with patch.object(lei,"fetch_json",return_value={"data":entity(org)}) as get:
            result=lei.lookup(key.lower(),"")
            self.assertEqual(get.call_args.args[-1],"/api/v1/lei-records/"+key)
            self.assertEqual(result["records"][0]["key"],key)

    @patch.object(lei, "fetch_json")
    def test_invalid_key_stays_local(self, read):
        self.assertTrue(lei.valid_key("5493001KJTIIGC8Y1R12"))
        self.assertFalse(lei.valid_key("5493001KJTIIGC8Y1R13"))
        with self.assertRaisesRegex(lei.SourceError,"input"):
            lei.lookup("A"*18+"01","")
        read.assert_not_called()
