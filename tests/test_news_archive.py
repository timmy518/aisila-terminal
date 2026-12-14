import unittest

from edition import PUBLIC


class NewsArchiveClockTests(unittest.TestCase):
    def test_clock(self):
        import ast
        import market_jobs
        from pathlib import Path
        import news_archive
        if PUBLIC:
            self.assertIsNone(market_jobs.backup)
            path = Path(news_archive.__file__).parent / "clock.py"
            self.assertEqual(ast.parse(path.read_text(encoding="utf-8-sig")).body, [])
            return
        self.assertIsNotNone(market_jobs.backup)
        from news_archive import clock as c
        self.assertEqual(c.day_of(53999),"1970-01-01")
        self.assertEqual(c.clock_of(54000),"1970-01-02 00:00")
        self.assertEqual(Path(c.folder_of("out", 31536000-9*3600)),Path("out")/"1971"/"1971-01"/"1971-01-01")


class NewsArchiveFilenamesTests(unittest.TestCase):
    def test_filenames(self):
        import ast
        import market_jobs
        from pathlib import Path
        import news_archive
        if PUBLIC:
            self.assertIsNone(market_jobs.backup)
            path = Path(news_archive.__file__).parent / "filenames.py"
            self.assertEqual(ast.parse(path.read_text(encoding="utf-8-sig")).body, [])
            return
        self.assertIsNotNone(market_jobs.backup)
        from news_archive.filenames import file_name
        name=file_name(dict(title="새  기사? "+("가"*100),src="A/B",ts=0))
        self.assertTrue(name.startswith("1970-01-01 [A／B] 새 기사？"))
        self.assertLessEqual(len(name.encode()),200)
        self.assertNotIn("/",name)


class NewsArchiveStateTests(unittest.TestCase):
    def test_state(self):
        import ast
        import market_jobs
        from pathlib import Path
        import news_archive
        if PUBLIC:
            self.assertIsNone(market_jobs.backup)
            path = Path(news_archive.__file__).parent / "state.py"
            self.assertEqual(ast.parse(path.read_text(encoding="utf-8-sig")).body, [])
            return
        self.assertIsNotNone(market_jobs.backup)
        from news_archive import state as s
        self.assertIs(s.STATE,market_jobs.backup.STATE)
        self.assertTrue({"saved","failed","total_saved","in_mb","out_mb"}<=s.STATE.keys())
        self.assertEqual(len({id(v) for v in (s.HOST_NEXT,s.HOST_REST,s.HOST_FAILS,s.HOST_BLOCKS)}),4)


class NewsArchiveHostsTests(unittest.TestCase):
    def test_hosts(self):
        import ast
        import market_jobs
        from pathlib import Path
        import news_archive
        if PUBLIC:
            self.assertIsNone(market_jobs.backup)
            path = Path(news_archive.__file__).parent / "hosts.py"
            self.assertEqual(ast.parse(path.read_text(encoding="utf-8-sig")).body, [])
            return
        self.assertIsNotNone(market_jobs.backup)
        from news_archive import hosts as h
        from unittest.mock import patch
        addresses=[(0,0,0,0,("192.0.2.10",443)),(0,0,0,0,("192.0.2.11",443))]
        with patch.object(h,"SERVER_OF",{}), patch.object(h.socket,"getaddrinfo",side_effect=[addresses,OSError()]) as lookup,patch.object(h.time,"time",return_value=20) as clock:
            self.assertEqual(h.server_of("example.invalid"),"192.0.2.10")
            self.assertEqual(h.server_of("example.invalid"),"192.0.2.10")
            lookup.assert_called_once()
            clock.return_value += 3600
            self.assertEqual(h.server_of("example.invalid"),"example.invalid")


class NewsArchiveDownloadTests(unittest.TestCase):
    def test_download(self):
        import ast
        import market_jobs
        from pathlib import Path
        import news_archive
        if PUBLIC:
            self.assertIsNone(market_jobs.backup)
            path = Path(news_archive.__file__).parent / "download.py"
            self.assertEqual(ast.parse(path.read_text(encoding="utf-8-sig")).body, [])
            return
        self.assertIsNotNone(market_jobs.backup)
        from news_archive import download as d
        from unittest.mock import patch
        with patch.dict(d.STATE, in_mb=0),patch.object(d.SESSION,"get") as call:
            r=call.return_value
            r.headers={"Content-Type":"Text/Html; charset=utf-8"}
            r.status_code=200
            r.url="final"
            r.raw.read.return_value=b"ok"
            self.assertEqual(d.fetch("stub",limit=2),(b"ok","text/html","final"))
            self.assertAlmostEqual(d.STATE["in_mb"],0.000002)
            with self.assertRaises(IOError):
                d.fetch("stub",limit=1)
            self.assertEqual(r.close.call_count,2)


class NewsArchiveCleanupTests(unittest.TestCase):
    def test_cleanup(self):
        import ast
        import market_jobs
        from pathlib import Path
        import news_archive
        if PUBLIC:
            self.assertIsNone(market_jobs.backup)
            path = Path(news_archive.__file__).parent / "cleanup.py"
            self.assertEqual(ast.parse(path.read_text(encoding="utf-8-sig")).body, [])
            return
        self.assertIsNotNone(market_jobs.backup)
        from news_archive.cleanup import _clean
        self.assertEqual(_clean([" ","글자크기","안내  문장","안내 문장","다음 문장"]),["안내 문장","다음 문장"])


class NewsArchiveQueueTests(unittest.TestCase):
    def test_queue(self):
        import ast
        import market_jobs
        from pathlib import Path
        import news_archive
        if PUBLIC:
            self.assertIsNone(market_jobs.backup)
            path = Path(news_archive.__file__).parent / "queue.py"
            self.assertEqual(ast.parse(path.read_text(encoding="utf-8-sig")).body, [])
            return
        self.assertIsNotNone(market_jobs.backup)
        from news_archive.queue import enqueue
        seen={"old":0}
        queue=[{"id":n} for n in range(4000)]
        items=[{"id":"old","lang":"ko"},{"id":"a","lang":"en"},{"id":"b","lang":"ko"}]
        enqueue(lambda:items+items,10,seen,queue)
        self.assertEqual(seen,{"old":0,"b":10})
        self.assertEqual((len(queue),queue[0]["id"],queue[-1]["id"]),(4000,1,"b"))


class NewsArchiveDrainTests(unittest.TestCase):
    def test_drain(self):
        import ast
        import market_jobs
        from pathlib import Path
        import news_archive
        if PUBLIC:
            self.assertIsNone(market_jobs.backup)
            path = Path(news_archive.__file__).parent / "drain.py"
            self.assertEqual(ast.parse(path.read_text(encoding="utf-8-sig")).body, [])
            return
        self.assertIsNotNone(market_jobs.backup)
        from news_archive import drain as d
        from unittest.mock import patch,Mock
        stop=Mock()
        stop.is_set.return_value=False
        queue=[{"link":"//example.invalid/a","_after":20},{"link":"//example.invalid/b"}]
        with patch.dict(d.HOST_NEXT,clear=True),patch.dict(d.HOST_REST,clear=True),patch.object(d,"server_of",return_value="test"), \
             patch.object(d.time,"time",side_effect=[10,10,12]),patch.object(d,"save_item",return_value="ok") as save:
            d.drain(stop,queue,11,"folder",False,0)
            save.assert_called_once_with("folder",{"link":"//example.invalid/b"},False,0)
            self.assertEqual(len(queue),1)
            self.assertEqual(d.HOST_NEXT["test"],13)


class NewsArchiveWorkerTests(unittest.TestCase):
    def test_worker(self):
        import ast
        import market_jobs
        from pathlib import Path
        import news_archive
        if PUBLIC:
            self.assertIsNone(market_jobs.backup)
            path = Path(news_archive.__file__).parent / "worker.py"
            self.assertEqual(ast.parse(path.read_text(encoding="utf-8-sig")).body, [])
            return
        self.assertIsNotNone(market_jobs.backup)
        from news_archive import worker as w
        from unittest.mock import patch,Mock
        stop=Mock()
        stop.is_set.side_effect=[False,False,True]
        with patch.dict(w.STATE),patch.object(w,"ready_folder",return_value="test"),patch.object(w,"restore_seen"), \
             patch.object(w,"drain"),patch.object(w,"pack_raw") as pack,patch.object(w,"photo_policy",return_value=(0,False)):
            w.run(stop,lambda:[],lambda:{"news_backup_raw":False})
            self.assertEqual(w.STATE["queue"],0)
            pack.assert_not_called()
            self.assertIn(20,[c.args[0] for c in stop.wait.call_args_list])


class NewsArchiveEntryTests(unittest.TestCase):
    def test_entry(self):
        import market_jobs, news_backup
        if PUBLIC:
            self.assertIsNone(market_jobs.backup)
            self.assertFalse(hasattr(news_backup,"run"))
        else:
            from news_archive import state, worker
            self.assertIs(news_backup.STATE,state.STATE)
            self.assertIs(news_backup.run,worker.run)


class ArchiveStartTests(unittest.TestCase):
    def test_public_archive_is_inactive(self):
        import ast
        import inspect
        from edition import PUBLIC
        import news_backup
        if PUBLIC:
            body = ast.parse(inspect.getsource(news_backup.start)).body[0].body
            self.assertEqual(len(body), 1)
            self.assertIsInstance(body[0], ast.Return)
            self.assertIsInstance(body[0].value, ast.Constant)
            self.assertIsNone(body[0].value.value)
        else:
            self.assertTrue(callable(news_backup.run))
