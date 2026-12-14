import unittest


class ResearchSymbolsTests(unittest.TestCase):
    def test_symbols(self):
        from fastapi import HTTPException
        from research.symbols import clean_symbol
        self.assertEqual(clean_symbol(" brk/b "), "BRK-B")
        with self.assertRaises(HTTPException) as caught:
            clean_symbol("")
        self.assertEqual(caught.exception.status_code, 400)


class ResearchSearchTests(unittest.TestCase):
    def test_search(self):
        from research import search as s, search_global
        from unittest.mock import patch
        kr = {"code": "001234", "typeCode": "KOSDAQ", "nationCode": "KOR", "name": "가나다"}
        us = {"symbol": "ABC", "exchange": "NMS", "quoteType": "EQUITY"}
        with patch.object(search_global.SESSION, "get") as get, patch.dict(s.SEARCH_CACHE, clear=True), patch.object(s.NAMES, "get", return_value={}):
            self.assertEqual(s.search_symbols(" ")["rows"], [])
            get.return_value.json.return_value = {"items": [kr]}
            self.assertEqual(s.search_symbols("001234", "research")["rows"][0]["sym"], "001234.KQ")
            get.return_value.json.return_value = {"quotes": [us, us, dict(us, symbol="TEST", exchange="OTHER")]}
            for query in ["abc", "ABC"]:
                self.assertEqual([x["sym"] for x in s.search_symbols(query)["rows"]], ["ABC"])
            self.assertEqual(get.call_count, 2)
            self.assertEqual(len(s.search_symbols("abc", "all")["rows"]), 2)


class ResearchSearchTypesTests(unittest.TestCase):
    def test_search_types(self):
        from research.search_types import US_EXCHANGES,RE_ANY_SYMBOL,SEARCH_TYPES
        self.assertIn("NMS",US_EXCHANGES)
        self.assertIn("CRYPTOCURRENCY",SEARCH_TYPES)
        for symbol in ("^NDX","X=F","BRK.B","BTC-USD","000001.KS"):
            self.assertTrue(RE_ANY_SYMBOL.fullmatch(symbol))
        for symbol in ("x","../file","A"*25,""):
            self.assertFalse(RE_ANY_SYMBOL.fullmatch(symbol))


class ResearchSearchKrTests(unittest.TestCase):
    def test_search_kr(self):
        from research import search_kr as m
        from unittest.mock import patch
        a=dict(code="000123",typeCode="KOSPI",nationCode="KOR",name="가나다")
        items=[dict(a,code="123"),dict(a,nationCode="US"),dict(a,typeCode="unknown"),a]
        items.extend(dict(a,code=str(200000+i),typeCode="KOSDAQ") for i in range(10))
        rows,seen=[],set()
        with patch.object(m.SESSION,"get") as get:
            get.return_value.json.return_value={"items":items}
            m.add_korean_listings("가",rows,seen)
            self.assertEqual(len(rows),8)
            self.assertEqual([v["sym"] for v in rows[:2]],["000123.KS","200000.KQ"])
            self.assertEqual(len(seen),8)


class ResearchSearchNamesTests(unittest.TestCase):
    def test_search_names(self):
        from research.search_names import add_local_names
        names={str(n):"회사 "+str(n) for n in range(20)}
        for wide,count in ((False,10),(True,14)):
            rows=[{"sym":"1"}]
            add_local_names("회사",names,rows,{"1"},wide)
            self.assertEqual(len(rows),count)
            self.assertEqual([r["sym"] for r in rows].count("1"),1)


class ResearchSearchQuotesTests(unittest.TestCase):
    def test_search_quotes(self):
        from research.search_quotes import add_quotes
        us=dict(symbol="ABC",quoteType="EQUITY",exchange="NMS",shortname="Sample")
        items=[us,us,dict(us,symbol="DEF",exchange="other"),dict(us,symbol="000123.KS",exchange="KRX"),dict(us,symbol="BTC-USD",quoteType="CRYPTOCURRENCY"),dict(us,symbol="wrong/symbol")]
        for wide,research,expected in [(False,False,["ABC"]),(False,True,["ABC","000123.KS"]),(True,False,["ABC","DEF","000123.KS","BTC-USD"])]:
            rows=[]
            add_quotes(items,rows,set(),{"ABC":"회사"},wide,research)
            self.assertEqual([i["sym"] for i in rows],expected)
            self.assertEqual(rows[0]["ko"],"회사")


class ResearchSearchGlobalTests(unittest.TestCase):
    def test_search_global(self):
        from research import search_global as m
        from unittest.mock import patch
        with patch.object(m.SESSION,"get") as get:
            get.return_value.json.return_value={}
            for wide,limit in [(False,10),(True,16)]:
                m.add_global_listings("abc",[],set(),{},wide,False)
                self.assertEqual(get.call_args.kwargs["params"],{"q":"abc","quotesCount":limit,"newsCount":0})
            get.return_value.raise_for_status.side_effect=ValueError()
            with self.assertRaises(ValueError):
                m.add_global_listings("error",[],set(),{},True,True)
