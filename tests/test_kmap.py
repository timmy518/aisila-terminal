import unittest


class KmapValuesTests(unittest.TestCase):
    def test_values(self):
        from kmap.values import _num, INDEXES
        self.assertEqual(INDEXES["k200"][:2], ("KOSPI", 200))
        self.assertEqual(INDEXES["q150"][:2], ("KOSDAQ", 150))
        self.assertEqual([_num(v) for v in [None, "bad", "12.5"]], [0, 0, 12.5])


class KmapClockTests(unittest.TestCase):
    def test_clock(self):
        from kmap import clock as c
        from datetime import datetime
        from unittest.mock import patch
        start = datetime(2026, 1, 5, tzinfo=c.KST).timestamp() * 1000
        self.assertEqual([c._ms_day(v) for v in [None, start - 1, start]], ["", "2026-01-04", "2026-01-05"])
        with patch.object(c, "datetime") as mock:
            for day, hour, expected in [(4, 10, False), (5, 7, False), (5, 8, True), (5, 19, True), (5, 20, False)]:
                mock.now.return_value = datetime(2026, 1, day, hour, tzinfo=c.KST)
                self.assertEqual(c._kr_open(), expected)
                self.assertEqual(c._today(), f"2026-01-{day:02d}")


class KmapFilesTests(unittest.TestCase):
    def test_files(self):
        from kmap.files import SECT_FILE, CONS_FILE
        from pathlib import Path
        import secret_vault
        self.assertNotEqual(SECT_FILE, CONS_FILE)
        self.assertEqual({Path(p).parent for p in (SECT_FILE, CONS_FILE)}, {Path(secret_vault.data_dir())})


class KmapTransportTests(unittest.TestCase):
    def test_transport(self):
        from kmap.transport import HTTP, NAVER_RT
        import requests
        self.assertIsInstance(HTTP, requests.Session)
        self.assertTrue(HTTP.headers["User-Agent"].startswith("Mozilla/"))
        self.assertTrue(NAVER_RT)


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


class KmapStateTests(unittest.TestCase):
    def test_state(self):
        from kmap import state as s
        self.assertEqual((s.VIEW_TTL, s.REST_BATCH, s.TICK_MAX), (30, 200, 6000))
        self.assertIsNot(s.TICKS["rows"], s.LIVE["last"])
        self.assertIn("seq", s.TICKS)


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


class KmapDiagnosticsTests(unittest.TestCase):
    def test_diagnostics(self):
        from kmap import diagnostics as d
        from unittest.mock import patch
        with patch.object(d, "_viewing",return_value=["k200"]), patch.dict(d.LIVE,syms={"k200":[(1,"000001.KS")]}), \
             patch.object(d, "TOSS_LAST",{"A":(1,1),"B":(2,2)}), patch.object(d,"_ms_day",side_effect=str), \
             patch.object(d,"_today",return_value="1"), patch.object(d,"_live_info",return_value={}) as report:
            out = d.get_kmap_live()
            self.assertEqual((out["map_syms"],out["ticks"]["toss_today"]), (1,1))
            report.assert_called_once_with([{"sym":"000001"}])


class KmapMountTests(unittest.TestCase):
    def test_mount(self):
        import kr_map as m
        from kmap import ticks, viewers
        self.assertIs(m.push, ticks.push)
        self.assertIs(m.live_syms, viewers.live_syms)
        self.assertEqual([r.path for r in m.router.routes], ["/api/mkt/kmap"+s for s in ["","/ticks","/live","/sectors"]])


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
