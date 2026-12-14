import unittest


class KmapNaverTests(unittest.TestCase):
    def test_naver(self):
        from kmap import naver as n
        from unittest.mock import patch
        from datetime import datetime
        at = "2026-01-02T12:00:00+09:00"
        rows = [{}, dict(itemCode="A", closePriceRaw=103, fluctuationsRatioRaw=3, localTradedAt=at, compareToPreviousClosePriceRaw=3)]
        with patch.object(n.HTTP, "get") as read, patch.object(n.time, "sleep") as wait:
            read.return_value.json.return_value = {"datas": rows}
            data = n.naver_quotes(["A"] * 51)
            self.assertEqual(read.call_count, 2)
            wait.assert_called_once_with(0.3)
            self.assertEqual(data, {"A": (103, 3, at[:10], 100, int(datetime.fromisoformat(at).timestamp()*1000))})
            self.assertEqual(n._naver_ms("bad"), 0)


class KmapHistoryTests(unittest.TestCase):
    def test_history(self):
        from kmap import history as h
        from unittest.mock import patch
        with patch.object(h.HTTP, "get") as send:
            self.assertEqual(h.yahoo_daily([]), {})
            send.assert_not_called()
            send.return_value.json.return_value = {"A": {"timestamp": [None, 57000, 67000], "close": [1, 2, None]}}
            self.assertEqual(h.yahoo_daily(["A"]*21), {"A": [("1970-01-02", 2)]})
            self.assertEqual(send.call_count, 2)


class KmapQuoteCacheTests(unittest.TestCase):
    def test_quote_cache(self):
        from kmap import quote_cache as c
        from unittest.mock import patch, Mock
        with patch.dict(c.ASKED, clear=True), patch.dict(c.HIST, key=(100, 8)), patch.dict(c.QUOTES, key=(100, 5)), \
             patch.object(c.time, "time", return_value=120), patch("builtins.print"):
            load = Mock(side_effect=RuntimeError())
            self.assertEqual(c._cached(c.QUOTES, "key", 30, load), (100, 5))
            load.assert_not_called()
            c._fresh_if_changed("key", ["A"])
            self.assertEqual(c._cached(c.QUOTES, "key", 30, load), (0, 5))
            load.assert_called_once_with()
            self.assertEqual(c.HIST["key"], (0, 8))


class KmapCoverageTests(unittest.TestCase):
    def test_coverage(self):
        from kmap import coverage as c
        from unittest.mock import patch
        with patch.object(c.toss, "kr_live_codes", side_effect=[{"A","C"},ValueError()]):
            stocks = [{"sym":"A"},{"sym":"B"}]
            self.assertEqual(c._live_info(stocks)["ws"],1)
            self.assertEqual(c._live_info(stocks)["ws"],0)


class KmapRowsTests(unittest.TestCase):
    def test_rows(self):
        from kmap import rows as m, quote_choice as q
        from unittest.mock import patch
        stocks = [dict(sym=x, name=x, sector="", ind="", cands=[], cap=v) for x,v in zip("AB",[1,3])]
        hist = {"A.KS":[(f"2026-01-{n:02d}", n*10) for n in range(1,23)]}
        with patch.object(m, "_today", return_value="2026-01-21"), patch.object(m, "_kr_open", return_value=True), \
             patch.object(m, "_receiving", return_value=True), patch.object(m.toss,"kr_live_codes",return_value=set("AB")), \
             patch.object(q, "_ms_day", return_value="2026-01-21"), patch.dict(q.TOSS_LAST, A=(220,30), B=(9,20)):
            a,b = m.map_rows(stocks, ".KS", {"A":(210,5,"2026-01-21",200,21),"B":(10,0,"2026-01-21",10,22)}, hist)
            self.assertEqual([a[x] for x in ("price","t","b1","d1","b5","d5","b20","w")], [220,30,200,10,160,37.5,10,25])
            self.assertEqual([b[x] for x in ("price","t","w","d5","d20")],[10,22,75,None,None])


class KmapSnapshotTests(unittest.TestCase):
    def test_snapshot(self):
        from kmap import snapshot as m
        from unittest.mock import patch
        with patch.dict(m.SECT, data=None, busy=True), patch.object(m, "ensure_sectors"), patch.object(m, "ensure_cons") as cons, patch.object(m, "_cached") as cache:
            result = m.get_kmap("bad")
            self.assertEqual((result["idx"],result["rows"],result["ts"],result["building"]), ("k200",[],0,True))
            cons.assert_called_once_with("k200")
            cache.assert_not_called()


class KmapQuoteChoiceTests(unittest.TestCase):
    def test_quote_choice(self):
        from kmap import quote_choice as q
        from unittest.mock import patch
        with patch.dict(q.TOSS_LAST,X=(120,40)),patch.object(q,"_ms_day",return_value="now"):
            old=(100,5,"yesterday")
            self.assertEqual(q.choose_quote("X",old,"now",True,False,{"X"},True),(100,100,0,"now",0))
            out=q.choose_quote("X",old,"now",True,True,{"X"},False)
            self.assertEqual((out[:2],round(out[2]),out[3:]),((120,100),20,("now",40)))
            self.assertEqual(q.choose_quote("X",(90,-10,"now",100,90),"now",False,True,{"X"},True),(90,100,-10,"now",90))
            self.assertEqual(q.choose_quote("X",(),"now",True,True,{"X"},True),(None,None,None,"",0))


class KmapPeriodsTests(unittest.TestCase):
    def test_periods(self):
        from kmap.periods import period_returns
        series=[(i,i) for i in range(1,26)]
        self.assertEqual(period_returns(series,21,21,20),(25,1900,16,1))
        self.assertEqual(period_returns(series,21,20,30),(100,None,16,1))
        self.assertEqual(period_returns([(1,0)]*6,3,3,50),(None,None,None,None))
        self.assertEqual(period_returns([],20,None,None),(None,None,None,None))
