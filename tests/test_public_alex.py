from unittest import TestCase
from unittest.mock import patch
from public_sources import alex


class ResearchTests(TestCase):
    def test_retracted_publications(self):
        item = {"id":"https://openalex.org/W123","doi":"https://doi.org/10.1234/test",
                "is_retracted":True,"title":"A test","authorships":["omitted"],"cited_by_count":0}
        with patch.object(alex,"fetch_json",return_value={"results":[item,{**item,"id":"bad"}]}) as read:
            out=alex.lookup("10.1234/test","test input")
            self.assertEqual(len(out["records"]),1)
            self.assertEqual(out["records"][0]["fields"]["철회"],"철회 표시 있음")
            self.assertNotIn("test input",str(out))
            self.assertNotIn("omitted",str(out))
            self.assertNotIn("authorships",read.call_args.kwargs["params"]["select"])
            self.assertEqual(alex.lookup("10.1234/other","test input")["records"],[])
