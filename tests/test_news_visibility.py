import unittest


class NewsSelectionTests(unittest.TestCase):
    def test_selection(self):
        from news.selection import visible_ids
        items = [{"id": i, "ts": 10000 - i, "title": "sample", "lang": "en", "cat": "market"} for i in range(3003)]
        items[0]["wide"] = 1
        items[3002]["flash"] = 1
        core, wide = visible_ids(items, 10000)
        self.assertNotIn(0, core)
        self.assertIn(0, wide)
        self.assertNotIn(3001, wide)
        self.assertTrue(3002 in core and 3002 in wide)


class NewsSearchTests(unittest.TestCase):
    def test_search(self):
        from news import search as m
        from unittest.mock import patch
        a={"id":1,"title":"A","src":"first","lang":"en"}
        b=dict(a,id=2,title="B",src="second")
        with patch.dict(m.NEWS_SCOPE,core={1}),patch.dict(m.NEWS_ALL,items=[b]*16000),patch.object(m,"_tr_cache",return_value={"B":"이름"}) as ko:
            self.assertEqual(m.select_items([a,b],"market","",0),[a])
            self.assertEqual(m.select_items([a],"all","",3000),[a])
            self.assertEqual(len(m.select_items([a],"all","",20000)),15000)
            ko.assert_not_called()
            self.assertEqual(m.select_items([a],"all","이름",2),[b,b])
            self.assertEqual(m.select_items([a],"all","SECOND",1),[b])


class NewsHoldStateTests(unittest.TestCase):
    def test_hold_state(self):
        from news import hold_state as m
        from unittest.mock import patch
        self.assertEqual(m.TR_HOLD,20)
        with patch.dict(m.TR_FIRST,clear=True):
            m.TR_FIRST["sample"]=7
            from news.hold_state import TR_FIRST
            self.assertEqual(TR_FIRST["sample"],7)


class NewsVisibilityTests(unittest.TestCase):
    def test_visibility(self):
        from news import visibility as m
        from unittest.mock import patch
        source={"title":"X","lang":"en"}
        korean={"title":"가","lang":"ko"}
        with patch.dict(m.TR_FIRST,clear=True),patch.object(m.time,"time",return_value=100) as now:
            self.assertEqual(m.visible_headlines([korean,source],{},True),([korean],{"X"}))
            now.return_value+=m.TR_HOLD
            self.assertEqual(m.visible_headlines([source],{},True),([source],{"X"}))
            self.assertEqual(m.TR_FIRST["X"],0)
            self.assertEqual(m.visible_headlines([source],{"X":"다"},True),([dict(source,ko="다")],set()))
            self.assertFalse(m.TR_FIRST)
            self.assertEqual(m.visible_headlines([source],{},False),([source],{"X"}))


class NewsConcurrentCleanupTests(unittest.TestCase):
    def test_concurrent_cleanup(self):
        from news import visibility as m
        from unittest.mock import patch
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        gate=Barrier(2)
        class Shared(dict):
            def snapshot(self):
                values=dict(self.items())
                gate.wait(5)
                return values
            def __iter__(self):
                return iter(self.snapshot())
            def copy(self):
                return self.snapshot()
        entries=Shared(stale=10)
        with patch.object(m,"TR_FIRST",entries), ThreadPoolExecutor(max_workers=2) as pool:
            futures=[pool.submit(m.visible_headlines,[],{},True) for _ in range(2)]
            for future in futures:
                self.assertEqual(future.result(timeout=10),([],set()))
        self.assertFalse(entries)
