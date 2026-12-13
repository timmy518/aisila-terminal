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


class KmapSectorSourceTests(unittest.TestCase):
    def test_sector_source(self):
        from kmap import sector_source as m
        from unittest.mock import patch
        with patch.dict(m.SECT), patch.object(m.toss, "get") as read:
            read.side_effect = [
                {"sectors": [{"sectorId": 1, "depth": 0, "name": "S"}]},
                {"stocks": [{"symbol": "A", "marketCapitalization": "4"}]},
                [{"symbol": "A"}, {"symbol": "B"}], [], [{"symbol": "B", "sharesOutstanding": 3}], [{"symbol": "B", "lastPrice": 5}],
            ]
            result = m.build_sectors()
            self.assertEqual(result["members"]["A"]["d0"], ["1"])
            self.assertEqual(result["sectors"]["1"]["cap"], 4)
            self.assertEqual(result["extra_caps"], {"B": 15})


class KmapSectorCacheTests(unittest.TestCase):
    def test_sector_cache(self):
        from kmap import sector_cache as m
        from unittest.mock import patch
        from tempfile import TemporaryDirectory
        from pathlib import Path
        with TemporaryDirectory() as tmp, patch.dict(m.SECT, data=None, tried=0, error=None, busy=False), \
             patch.object(m, "DATA_DIR", tmp), patch.object(m, "SECT_FILE", str(Path(tmp, "sample.json"))), \
             patch.object(m, "build_sectors", return_value={"ts": 1000}), patch.object(m.time, "time", return_value=1500) as now, \
             patch.object(m.threading, "Thread") as thread:
            m._refresh_sectors()
            self.assertFalse(Path(m.SECT_FILE + ".tmp").exists())
            m.SECT["data"] = None
            m.ensure_sectors()
            thread.assert_not_called()
            self.assertEqual(m.SECT["data"], {"ts": 1000})
            now.return_value += m.SECT_TTL
            m.ensure_sectors()
            m.ensure_sectors()
            thread.return_value.start.assert_called_once()


class KmapConstituentsTests(unittest.TestCase):
    def test_constituents(self):
        from kmap import constituents as c
        from unittest.mock import patch
        import main
        with patch.object(c.HTTP, "get") as send:
            sample = {"pdf": {"gijunYMD": "2026.01.02", "list": [{"itmNo": f"{n:06d}"} for n in range(200)] + [{"itmNo": "CASH"}]}}
            send.return_value.json.return_value = sample
            value = c.fetch_cons("k200")
            if len(main.app.routes) == 86:
                self.assertEqual((value["date"], len(value["codes"])), ("2026-01-02", 200))
                sample["pdf"]["list"] = []
                with self.assertRaises(ValueError):
                    c.fetch_cons("k200")
            else:
                self.assertIsNone(value)
                send.assert_not_called()


class KmapMembershipCacheTests(unittest.TestCase):
    def test_membership_cache(self):
        from kmap import membership_cache as m
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from pathlib import Path
        import main
        enabled = len(main.app.routes) == 86
        with TemporaryDirectory() as tmp, patch.object(m, "DATA_DIR", tmp), patch.object(m, "CONS_FILE", str(Path(tmp, "sample.json"))), \
             patch.dict(m.CONS, data=None, busy=set(), tried={}, error={}), patch.object(m.threading, "Thread") as thread, \
             patch.object(m, "fetch_cons", return_value={"codes": {"000001": "A"}}) as read:
            m.ensure_cons("k200")
            if enabled:
                thread.return_value.join.assert_called_once_with(5)
            else:
                thread.assert_not_called()
            m._refresh_cons("k200")
            self.assertEqual(Path(m.CONS_FILE).exists(), enabled)
            self.assertEqual(m.cons_of("k200"), read.return_value if enabled else None)


class KmapSelectionTests(unittest.TestCase):
    def test_selection(self):
        from kmap import selection as s
        from unittest.mock import patch
        import main
        data = {"sectors": {"x": dict(name="S", cap=15)}, "universe": {"KOSPI": {"A":"A","B":"B","D":"D"}, "KOSDAQ": {"C":"C"}},
                "members": {"A": dict(cap=5, d0=["x"], d1=[])}, "extra_caps": {"B":10,"C":20}}
        with patch.dict(s.SECT, data=data), patch.dict(s.CONS, error={}, busy=set()):
            self.assertEqual([v["sym"] for v in s.pick("k200")], ["B", "A"])
            actual = {"codes": {"A":"A","C":"C"}}
            row, = s.pick("k200", actual)
            self.assertEqual((row["sym"], row["sector"]), ("A", "S"))
            self.assertEqual(s._basis("k200", actual, [row])["listed"], 2)
            self.assertEqual("게시본" in s._basis("k200", None, [])["why"], len(main.app.routes) == 81)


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


class KmapViewersTests(unittest.TestCase):
    def test_viewers(self):
        from kmap import viewers as v
        from unittest.mock import patch
        with patch.dict(v.LIVE, views={"k200": 100, "q150": 90}, tick_seen=96, merged=((), 0, []),
                        syms={"k200": [(1, "A")], "q150": [(3, "B")]}), \
             patch.object(v, "_kr_open", return_value=True), patch.object(v.time, "time", return_value=110) as clock:
            self.assertEqual(v.live_syms(), ["B", "A"])
            clock.return_value = 120
            self.assertEqual(v.live_syms(), ["A"])
            clock.return_value = 126
            self.assertFalse(v.live_syms())


class KmapTicksTests(unittest.TestCase):
    def test_ticks(self):
        from kmap import ticks as t
        from unittest.mock import patch
        with patch.dict(t.TICKS, seq=0, rows=[]), patch.dict(t.TOSS_LAST, clear=True), patch.object(t, "TICK_MAX", 4), \
             patch.object(t, "_today", return_value="day"), patch.object(t, "_ms_day", side_effect=lambda n: "day" if n > 1 else "prev"):
            t.push([("000001.KS", 3, 3, 1), ("000001.KS", 4, 2, 1), ("000002.KQ", 1, 1, 1)])
            self.assertEqual(t.TOSS_LAST, {"000001": (3, 3)})
            t.push([("000001.KS", 5, 4, 1)] * 2)
            self.assertEqual([r[0] for r in t.TICKS["rows"]], [3, 4, 5])
            self.assertEqual(t.TOSS_LAST["000001"], (5, 4))


class KmapPollListTests(unittest.TestCase):
    def test_poll_list(self):
        from kmap import poll_list as p
        from unittest.mock import patch
        with patch.object(p, "_viewing", return_value=["k200"]), patch.dict(p.LIVE, syms={"k200": [(1, "000001.KS"), (2, "000002.KS")]}), \
             patch.object(p.toss, "kr_live_codes", side_effect=[{"000001"}, RuntimeError()]):
            self.assertEqual(p._rest_want(), {"000002":"000002.KS"})
            self.assertEqual(len(p._rest_want()), 2)


class KmapPollQuotesTests(unittest.TestCase):
    def test_poll_quotes(self):
        from kmap import poll_quotes as p
        from unittest.mock import patch
        row = {"symbol": "A", "lastPrice": 1, "timestamp": "2026-01-05T10:00:00+09:00"}
        response = [row, dict(row, timestamp="2025-12-01T10:00:00+09:00")]
        with patch.object(p, "_rest_want", return_value={"A":"A.KS","B":"B.KS"}), patch.dict(p.LIVE, last={}), \
             patch.object(p, "_today", return_value="2026-01-05"), patch.object(p, "REST_BATCH", 1), patch.object(p, "push") as push, \
             patch.object(p.toss, "get", side_effect=[response, RuntimeError(), response, []]):
            with self.assertRaises(RuntimeError):
                p._rest_once()
            self.assertEqual(len(push.call_args.args[0]), 1)
            self.assertEqual(p.LIVE["last"]["A"][0], 1)
            self.assertEqual(p._rest_once(), [])


class KmapPollLoopTests(unittest.TestCase):
    def test_poll_loop(self):
        from kmap import poll_loop as p
        from unittest.mock import patch
        with patch.dict(p.LIVE, polls=2, rows=3, thread=True, rest_syms=4), patch.object(p, "_viewing", side_effect=[True,False]), \
             patch.object(p, "_kr_open", return_value=True), patch.object(p, "_receiving", return_value=True), \
             patch.object(p.toss, "conf", return_value=True), patch.object(p, "_rest_once", return_value=[1,2]), patch.object(p.time, "sleep") as nap:
            p._rest_loop()
            nap.assert_called_once()
            self.assertEqual([p.LIVE[k] for k in ("polls","rows","rest_syms","thread")], [3,5,0,None])


class KmapWorkersTests(unittest.TestCase):
    def test_workers(self):
        from kmap import workers as w
        from unittest.mock import patch
        with patch.dict(w.LIVE, thread=None), patch.object(w, "THREADS", True), patch.object(w, "_kr_open", return_value=True), \
             patch.object(w, "_viewing", return_value=True), patch.dict(w.sys.modules, market=object()), patch.object(w.threading, "Thread") as ctor:
            t = w._rest_thread_locked()
            self.assertIs(w.LIVE["thread"], t)
            self.assertIsNone(w._rest_thread_locked())
            ctor.assert_called_once()
            t.start.side_effect = RuntimeError("stub")
            w._start_rest(t)
            self.assertIsNone(w.LIVE["thread"])


class KmapWatchTests(unittest.TestCase):
    def test_watch(self):
        from kmap import watch as w
        from unittest.mock import patch
        from threading import Lock
        lock = Lock()
        with patch.dict(w.LIVE, syms={}, views={}), patch.object(w, "LIVE_LOCK", lock), patch.object(w, "_rest_thread_locked", return_value=1), \
             patch.object(w, "_start_rest", side_effect=lambda th: self.assertFalse(lock.locked())) as launch:
            w._note_view("k200", [{"sym":"000001","cap":4}], ".KS")
            launch.assert_called_once_with(1)
            self.assertEqual(w.LIVE["syms"], {"k200":[(4,"000001.KS")]})
            self.assertIn("k200", w.LIVE["views"])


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


class KmapUpdatesTests(unittest.TestCase):
    def test_updates(self):
        from kmap import updates as m
        from unittest.mock import patch
        ticks = [(1,"A.KS",10,12,"a"),(2,"B.KQ",20,12,"b"),(3,"A.KS",11,13,"a")]
        with patch.dict(m.LIVE, syms={"q150":[]}, views={"k200":1}), patch.object(m, "_rest_thread_locked", return_value=None), \
             patch.dict(m.TICKS, seq=3, rows=ticks, waiting=0), patch.object(m.time, "sleep"):
            result = m.get_kmap_ticks(1,"q150","k200")
            self.assertEqual(result, {"seq":3,"rows":[["B.KQ",20,12,"b"]]})
            self.assertEqual(set(m.LIVE["views"]), {"q150"})
            self.assertEqual(m.TICKS["waiting"],0)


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


class KmapSectorsTests(unittest.TestCase):
    def test_sectors(self):
        from kmap import sectors as s
        from unittest.mock import patch
        data = dict(members={"A":{"d1":[1,2]}}, universe={"K":["A"]}, sectors={k:dict(name=k,depth=0,n=2,cap=i) for i,k in enumerate("ab")})
        with patch.object(s, "ensure_sectors"), patch.dict(s.SECT, data=data):
            out = s.get_kmap_sectors()
            self.assertEqual(out["d1_per_stock"], {"2":1})
            self.assertEqual(out["top_depth0"][0], ["b",2,1])
            self.assertEqual(out["sectors"], {"depth0":2,"depth1":0,"depth2":0})


class KmapMountTests(unittest.TestCase):
    def test_mount(self):
        import kr_map as m
        from kmap import ticks, viewers
        self.assertIs(m.push, ticks.push)
        self.assertIs(m.live_syms, viewers.live_syms)
        self.assertEqual([r.path for r in m.router.routes], ["/api/mkt/kmap"+s for s in ["","/ticks","/live","/sectors"]])


class KmapMembersTests(unittest.TestCase):
    def test_members(self):
        from kmap import members as m
        from unittest.mock import patch
        items=[{"sectorId":5,"depth":0},{"sectorId":7,"depth":1}]
        progress={}
        with patch.object(m.toss,"get",side_effect=[{"stocks":[{"symbol":"A"},{"symbol":"B","marketCapitalization":"4"}]},{"stocks":[{"symbol":"A","marketCapitalization":"7"},{}]}]):
            members, sizes=m.sector_members(items,progress)
            self.assertEqual(members["A"],{"name":"A","cap":7,"d0":["5"],"d1":["7"]})
            self.assertEqual(sizes,{"5":[2,4],"7":[2,7]})
            self.assertIn("2/2",progress["progress"])


class KmapUniverseTests(unittest.TestCase):
    def test_universe(self):
        from kmap import universe as m
        from unittest.mock import patch
        with patch.object(m.toss,"get",side_effect=[[{"symbol":"A"},{}],[{"symbol":"C","name":"CC"}]]) as request:
            self.assertEqual(m.common_stocks({}),{"KOSPI":{"A":"A"},"KOSDAQ":{"C":"CC"}})
            self.assertEqual([c.args[1] for c in request.call_args_list],[{"market":v,"securityType":"STOCK","commonShare":"true"} for v in ("KOSPI","KOSDAQ")])


class KmapUnclassifiedTests(unittest.TestCase):
    def test_unclassified(self):
        from kmap import unclassified as m
        from unittest.mock import patch
        universe={"KOSPI":dict.fromkeys(str(i) for i in range(202))}
        with patch.object(m.toss,"get",side_effect=[[{"symbol":"1","sharesOutstanding":"4"},{"symbol":"2","sharesOutstanding":3}],[{"symbol":"1","lastPrice":10},{"symbol":"3","lastPrice":15}],[],[]]) as request:
            self.assertEqual(m.outside_caps(universe,{"0":{}},{}),{"1":40})
            self.assertEqual([len(c.args[1]["symbols"].split(",")) for c in request.call_args_list],[200,200,1,1])
            self.assertEqual(request.call_args.args[1]["symbols"],"201")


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
