import unittest


class ResearchSecTests(unittest.TestCase):
    def test_sec(self):
        from research import sec as s
        from unittest.mock import patch
        with patch.dict(s.SEC, skip=0, fails=0, last=0), patch.object(s.secret_vault, "get_secret", return_value="") as config, \
             patch.object(s.requests, "get") as send, patch.object(s.time, "time", return_value=5000):
            with self.assertRaises(RuntimeError):
                s.sec_get("sample")
            send.assert_not_called()
            config.return_value = "example"
            send.return_value.status_code, send.return_value.text = 429, ""
            with self.assertRaises(RuntimeError):
                s.sec_get("sample")
            self.assertEqual(s.SEC["skip"], 5900)
            with self.assertRaises(s.SecResting):
                s.sec_get("sample")
            send.assert_called_once()


class ResearchSecTickersTests(unittest.TestCase):
    def test_sec_tickers(self):
        from research import sec_tickers as s
        from unittest.mock import patch
        with patch.dict(s.SEC, ciks=None), patch.object(s, "sec_get", return_value={"0": {"ticker": "aaa-b", "cik_str": "001"}}) as send:
            self.assertEqual(s.sec_cik("AAA.B"), 1)
            self.assertEqual(s.sec_cik("AAA-B"), 1)
            self.assertIsNone(s.sec_cik("MISSING"))
            send.assert_called_once()


class ResearchSecFilingsTests(unittest.TestCase):
    def test_sec_filings(self):
        from research import sec_filings as s
        from unittest.mock import patch
        recent = {"form": ["8-K", "10-K"], "items": ["9.01, 2.02"], "accessionNumber": ["01-02", "03-04"], "primaryDocument": ["sample.htm"]}
        with patch.dict(s.SEC), patch.object(s, "sec_cik", return_value=1), patch.object(s, "sec_get", return_value={"filings": {"recent": recent}}):
            a, b = s.load_sec_filings("ABC")
            self.assertNotIn("9.01", a["note"])
            self.assertTrue(a["link"].endswith("/1/0102/sample.htm"))
            self.assertTrue(b["link"].endswith("/03-04-index.htm"))
            self.assertIsNone(b["period"])


class ResearchFilingItemsTests(unittest.TestCase):
    def test_filing_items(self):
        from research import filing_items as fi
        from unittest.mock import patch
        import main
        with patch.dict(fi.FILING_ITEMS, clear=True), patch.object(fi.SESSION, "get") as get:
            get.return_value.text = "<p>Item 2.02</p> Item 2.02"
            expected = ["2.02"] if len(main.app.routes) == 86 else []
            self.assertEqual(fi.filing_items("mock"), expected)
            self.assertEqual(fi.filing_items("mock"), expected)
            self.assertEqual(get.call_count, len(expected))


class ResearchNasdaqFilingsTests(unittest.TestCase):
    def test_nasdaq_filings(self):
        from research import nasdaq_filings as n
        from unittest.mock import patch
        with patch.object(n, "nasdaq_api", side_effect=[{}, {"rows": [1]}]) as request:
            self.assertEqual(n.nasdaq_filings("AAA-B"), [1])
            self.assertIn("/AAA.B/", request.call_args_list[0].args[0])
            self.assertIn("/AAA.A/", request.call_args_list[1].args[0])


class ResearchFilingsTests(unittest.TestCase):
    def test_filings(self):
        from research import filings as f
        from unittest.mock import patch
        fallback = [{"formType": "10-Q", "filed": "1/3/2026", "view": {"docLink": "invalid"}}]
        with patch.object(f, "load_sec_filings", side_effect=f.SecResting), patch.object(f, "nasdaq_filings", return_value=fallback):
            result = f.load_stock_filings("ABC")
            self.assertEqual(result["source"], "nasdaq")
            self.assertEqual(result["rows"][0]["filed"], "2026-01-03")
            self.assertEqual(result["rows"][0]["link"], "")


class ResearchDartTests(unittest.TestCase):
    def test_dart(self):
        from research import dart
        from unittest.mock import patch
        with patch.object(dart.secret_vault, "get_secret", return_value="") as key, patch.object(dart.requests, "get") as get:
            with self.assertRaises(RuntimeError):
                dart.dart_request("sample")
            get.assert_not_called()
            key.return_value = "example"
            get.return_value.status_code = 302
            with self.assertRaises(RuntimeError):
                dart.dart_request("sample")
            self.assertFalse(get.call_args.kwargs["allow_redirects"])
            get.return_value.close.assert_called_once()


class ResearchDartCodesTests(unittest.TestCase):
    def test_dart_codes(self):
        from research import dart_codes as d
        from unittest.mock import patch
        from io import BytesIO
        from zipfile import ZipFile
        buf = BytesIO()
        with ZipFile(buf, "w") as z:
            z.writestr("CORPCODE.xml", "<r><list><stock_code>001234</stock_code><corp_code>00005678</corp_code></list><list/></r>")
        with patch.object(d, "dart_request") as request:
            request.return_value.content = buf.getvalue()
            self.assertEqual(d.load_dart_codes(), {"001234": "00005678"})


class ResearchDartFilingsTests(unittest.TestCase):
    def test_dart_filings(self):
        from research import dart_filings as d
        from unittest.mock import patch
        with patch.object(d.DART_CODES, "get", return_value={"123456": "00000001"}), patch.object(d, "dart_request") as request:
            self.assertTrue(d.load_dart_filings("000000.KQ", 1)["unmapped"])
            request.return_value.json.return_value = {"status": "013"}
            self.assertEqual(d.load_dart_filings("123456.KQ", 1)["rows"], [])
            row = {"rcept_no": "20260102001234", "rcept_dt": "20260102", "report_nm": "변동", "flr_nm": "예시"}
            request.return_value.json.return_value = {"status": "000", "list": [row, dict(row, rcept_no="error")], "total_page": "2"}
            data = d.load_dart_filings("123456.KQ", 2, ownership=True)
            self.assertEqual([r["receipt"] for r in data["rows"]], [row["rcept_no"]])
            self.assertEqual(request.call_args.kwargs["page_no"], 2)
            self.assertEqual(request.call_args.kwargs["pblntf_detail_ty"], "D002")


class ResearchOwnershipTests(unittest.TestCase):
    def test_ownership(self):
        from research import ownership as o
        from unittest.mock import patch
        with patch.object(o, "dart_request") as request:
            chunks = request.return_value.__enter__.return_value.iter_content
            for content in (b"<result><status>014</status></result>", b"x" * (4 * 1024 * 1024 + 1)):
                chunks.return_value = [content]
                self.assertEqual(o.dart_ownership_changes("sample"), {"rows": []})
            self.assertTrue(request.call_args.kwargs["stream"])


class ResearchDisclosuresTests(unittest.TestCase):
    def test_disclosures(self):
        from research import disclosures as d
        from unittest.mock import patch
        from fastapi import HTTPException
        with patch.object(d, "research_symbol", return_value="123456.KS"), patch.object(d, "stock_cached", return_value={"stock": "000001"}) as cached:
            for query in [lambda: d.get_stock_filings("test", 0), lambda: d.get_stock_insider("test", 10001),
                          lambda: d.get_stock_insider("test", receipt="invalid")]:
                with self.assertRaises(HTTPException) as error:
                    query()
                self.assertEqual(error.exception.status_code, 400)
            cached.assert_not_called()
            with self.assertRaises(HTTPException) as error:
                d.get_stock_insider("test", receipt="20260102000001")
            self.assertEqual(error.exception.status_code, 404)
