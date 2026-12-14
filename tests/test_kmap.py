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


class KmapStateTests(unittest.TestCase):
    def test_state(self):
        from kmap import state as s
        self.assertEqual((s.VIEW_TTL, s.REST_BATCH, s.TICK_MAX), (30, 200, 6000))
        self.assertIsNot(s.TICKS["rows"], s.LIVE["last"])
        self.assertIn("seq", s.TICKS)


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
