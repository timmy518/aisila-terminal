import unittest


class RelaySupplementTests(unittest.TestCase):
    def test_supplement(self):
        from relay import supplement as s
        from unittest.mock import patch
        with patch.dict(s.STATE, seq=4), patch.dict(s.EXTRA, clear=True), patch.dict(s.LAST, clear=True), \
             patch.object(s.time, "time", return_value=100) as clock:
            s.inject([("A", 1.1234566, 2, 102)], "toss-fb")
            self.assertEqual(s.LAST["A"], [5, 1.123457, 2, 102])
            self.assertTrue(s.toss_covering())
            clock.return_value = 115
            self.assertFalse(s.toss_covering())


class RelayBatchTests(unittest.TestCase):
    def test_batch(self):
        from relay import batch as b
        from unittest.mock import patch
        import main
        import json
        data = [None, ["A.B", "XX"], None, None, None, [12]] + [None] * 10 + [[15]]
        body = json.dumps([[None, None, json.dumps([[data]])]]).encode()
        with patch("urllib.request.urlopen") as send:
            send.return_value.__enter__.return_value.read.return_value = body
            enabled = len(main.app.routes) == 86
            self.assertEqual(b.google_ask([["A.B", "XX"]]), [("A-B", "XX", 12, 15)] if enabled else [])
            self.assertEqual(send.call_count, int(enabled))


class RelayFallbackTests(unittest.TestCase):
    def test_fallback(self):
        from relay import fallback as f
        from unittest.mock import patch
        from pathlib import Path
        import secret_vault
        self.assertEqual(Path(f.EXCH_FILE).parent, Path(secret_vault.data_dir()))
        with patch.object(f, "yahoo_down", return_value=False), patch.object(f, "google_ask") as send, \
             patch.dict(f.GOOGLE, exch={}, thread=None):
            f.google_loop()
            send.assert_not_called()


class RelayQuotesTests(unittest.TestCase):
    def test_quotes(self):
        from relay import quotes as q
        from unittest.mock import patch
        from fastapi import HTTPException
        with patch.object(q, "want") as want, patch.object(q, "yahoo_down", return_value=False), \
             patch.dict(q.STATE, seq=7, conns=[]), patch.object(q, "LAST", {"A": [7, 2, 3, 4]}), \
             patch.object(q.NEWS, "wait") as wait, patch.dict(q.EXTRA, clear=True):
            with self.assertRaises(HTTPException):
                q.yrelay(syms="!")
            result = q.yrelay(after=20, syms="a,A,!,,b")
            want.assert_called_once_with(["A", "B"])
            self.assertEqual((result["seq"], result["rows"]), (7, [["A", 2, 3, 4]]))
            self.assertEqual(q.yrelay(after=7, syms="a", wait=12)["rows"], [])
            wait.assert_called_once_with(timeout=3.0)


class RelayExchangeLookupTests(unittest.TestCase):
    def test_exchange_lookup(self):
        from relay import exchange_lookup as m
        from unittest.mock import Mock, patch
        query=Mock(return_value=[("X-Y","NYSE",10,0)])
        exch={"A":"NASDAQ"}
        with patch.object(m.time,"sleep") as pause:
            first=m.find_exchanges(["A","X-Y","C"],exch,query)
            self.assertEqual(first,["X-Y","C"])
            self.assertEqual(exch,{"A":"NASDAQ","X-Y":"NYSE","C":""})
            self.assertEqual(m.find_exchanges(["C"],exch,query),[])
            query.assert_called_once_with([["X.Y","NASDAQ"],["X.Y","NYSE"],["C","NASDAQ"],["C","NYSE"]])
            pause.assert_called_once_with(1)


class RelaySupplementalRowsTests(unittest.TestCase):
    def test_supplemental_rows(self):
        from relay import supplemental_rows as m
        from unittest.mock import patch
        with patch.dict(m.STATE,seq=3),patch.dict(m.GOOGLE,rows=0),patch.dict(m.LAST,clear=True):
            m.publish_rows([("A","NYSE",5,6),("X","NYSE",0,3)],True,19)
            self.assertEqual(m.LAST,{"A":[4,5,1,19]})
            m.publish_rows([("A","NYSE",5,6),("B","NASDAQ",4,None)],False,20)
            self.assertEqual(m.LAST,{"A":[5,6,2,20],"B":[6,4,1,20]})
            self.assertEqual(m.GOOGLE["rows"],4)


class RelayExchangeCacheTests(unittest.TestCase):
    def test_exchange_cache(self):
        from relay import exchange_cache as m
        from pathlib import Path
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder,"sub","map.json")
            self.assertEqual(m.load_cache(str(path)),{})
            m.save_cache(str(path),{"B":"NYSE","X":""})
            self.assertEqual(m.load_cache(str(path)),{"B":"NYSE","X":""})
            self.assertFalse(Path(str(path)+".tmp").exists())
            path.write_text("{",encoding="utf-8")
            self.assertEqual(m.load_cache(str(path)),{})
