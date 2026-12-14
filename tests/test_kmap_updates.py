import unittest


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
