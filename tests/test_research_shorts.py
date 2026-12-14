import unittest


class ResearchFinraFileTests(unittest.TestCase):
    def test_finra_file(self):
        from research import finra_file as f
        from unittest.mock import patch
        with patch.dict(f.FINRA_DAYS, clear=True), patch.object(f.SESSION, "get") as get, patch.object(f.time, "time", return_value=100) as clock:
            get.return_value.status_code = 404
            self.assertIsNone(f._finra_text("20260101"))
            self.assertIsNone(f._finra_text("20260101"))
            get.assert_called_once()
            clock.return_value = 3800
            get.return_value.status_code, get.return_value.text = 200, "Date|Symbol"
            self.assertEqual(f._finra_text("20260101"), "Date|Symbol")
            self.assertEqual(get.call_count, 2)


class ResearchFinraTests(unittest.TestCase):
    def test_finra(self):
        from research import finra as f
        from unittest.mock import patch
        with patch.object(f, "_finra_text", return_value="Date|Symbol\n20260101|AAA/B|3|0|9"):
            rows = f.finra_short_volume("AAA-B", 2)
            self.assertEqual(len(rows), 2)
            self.assertLess(rows[0]["date"], rows[1]["date"])
            self.assertEqual((rows[0]["short"], rows[0]["total"]), (3, 9))
            self.assertEqual(f.finra_short_volume("A", 2), [])


class ResearchShortInterestTests(unittest.TestCase):
    def test_short_interest(self):
        from research import short_interest as s
        from unittest.mock import patch
        with patch.object(s, "nasdaq_api", side_effect=RuntimeError), patch.object(s, "finra_short_volume", return_value=[1]), patch("builtins.print"):
            self.assertEqual(s.load_stock_short("ABC"), {"table": [], "daily": [1]})


class ResearchKrShortSourceTests(unittest.TestCase):
    def test_kr_short_source(self):
        from research import kr_short_source as s
        from unittest.mock import patch
        with patch("toss.get", return_value={"records": [None, {}, {"date": "test"}]}) as get:
            self.assertEqual(s._kr_short_part("sample"), ([{"date": "test"}], ""))
            get.assert_called_once_with("sample", {"count": s.KR_SHORT_DAYS})


class ResearchKrShortTests(unittest.TestCase):
    def test_kr_short(self):
        from research import kr_short as k
        from datetime import datetime
        from unittest.mock import patch
        rows = [{"date": "2026-01-03", "updatedAt": "new", "shortSellingVolume": "15"}, {"date": "2026-01-02"}]
        with patch.object(k, "_kr_short_part", side_effect=[(rows, ""), ([], "none")]), patch.object(k, "datetime") as clock:
            data = k.load_kr_short("001234.KS")
            self.assertEqual([r["vol"] for r in data["daily"]], [None, 15.0])
            self.assertEqual((data["updated"], data["why"]["lend"]), ("new", "none"))
            for minute, ttl in [(29, 21600), (30, 1800)]:
                clock.now.return_value = datetime(2026, 1, 2, 15, minute)
                self.assertEqual(k._kr_short_ttl(), ttl)


class ResearchShortFieldsTests(unittest.TestCase):
    def test_short_fields(self):
        from research.short_fields import short_interest
        value=short_interest({"shortPercentOfFloat":{"raw":0.08},"sharesShort":9,"sharesShortPriorMonth":4,"shortRatio":3,"dateShortInterest":100})
        self.assertEqual(value,{"pctFloat":0.08,"shares":9,"prior":4,"days":3,"date":100})
        self.assertTrue(all(v is None for v in short_interest({}).values()))
