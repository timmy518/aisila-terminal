import unittest


class NewsArchiveClockTests(unittest.TestCase):
    def test_clock(self):
        import ast
        import main
        import market_jobs
        from pathlib import Path
        import news_archive
        if len(main.app.routes) == 81:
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
        import main
        import market_jobs
        from pathlib import Path
        import news_archive
        if len(main.app.routes) == 81:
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
        import main
        import market_jobs
        from pathlib import Path
        import news_archive
        if len(main.app.routes) == 81:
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
        import main
        import market_jobs
        from pathlib import Path
        import news_archive
        if len(main.app.routes) == 81:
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
        import main
        import market_jobs
        from pathlib import Path
        import news_archive
        if len(main.app.routes) == 81:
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
        import main
        import market_jobs
        from pathlib import Path
        import news_archive
        if len(main.app.routes) == 81:
            self.assertIsNone(market_jobs.backup)
            path = Path(news_archive.__file__).parent / "cleanup.py"
            self.assertEqual(ast.parse(path.read_text(encoding="utf-8-sig")).body, [])
            return
        self.assertIsNotNone(market_jobs.backup)
        from news_archive.cleanup import _clean
        self.assertEqual(_clean([" ","글자크기","안내  문장","안내 문장","다음 문장"]),["안내 문장","다음 문장"])


class NewsArchiveRecoveryTests(unittest.TestCase):
    def test_recovery(self):
        import ast
        import main
        import market_jobs
        from pathlib import Path
        import news_archive
        if len(main.app.routes) == 81:
            self.assertIsNone(market_jobs.backup)
            path = Path(news_archive.__file__).parent / "recovery.py"
            self.assertEqual(ast.parse(path.read_text(encoding="utf-8-sig")).body, [])
            return
        self.assertIsNotNone(market_jobs.backup)
        from news_archive import recovery as r
        from unittest.mock import patch
        with patch.dict(r.HOST_FAILS,clear=True),patch.dict(r.HOST_REST,clear=True),patch.dict(r.HOST_BLOCKS,clear=True),patch.dict(r.STATE,failed=0),patch.object(r.time,"time",return_value=100):
            it={}
            for i in [1,2]:
                self.assertIsNone(r.failed_item(it,"test",r.requests.Timeout()))
                self.assertEqual(it,{"_tries":i,"_after":700})
            self.assertTrue(r.failed_item(it,"test",r.requests.Timeout()).startswith("받지 못함"))
            for delay in [1800,3600]:
                r.failed_item(it,"other",IOError("429"))
                self.assertEqual(r.HOST_REST["other"],100+delay)
            self.assertEqual(r.STATE["failed"],3)


class NewsArchiveDestinationTests(unittest.TestCase):
    def test_destination(self):
        import ast
        import main
        import market_jobs
        from pathlib import Path
        import news_archive
        if len(main.app.routes) == 81:
            self.assertIsNone(market_jobs.backup)
            path = Path(news_archive.__file__).parent / "destination.py"
            self.assertEqual(ast.parse(path.read_text(encoding="utf-8-sig")).body, [])
            return
        self.assertIsNotNone(market_jobs.backup)
        from news_archive.destination import destination
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as root:
            item=dict(src="sample",title="headline",ts=0,id="123456789")
            name,path=destination(root,item)
            Path(path).touch()
            other,target=destination(root,item)
            self.assertEqual(other,name+" (123456)")
            self.assertNotEqual(path,target)


class NewsArchiveSaveTests(unittest.TestCase):
    def test_save(self):
        import ast
        import main
        import market_jobs
        from pathlib import Path
        import news_archive
        if len(main.app.routes) == 81:
            self.assertIsNone(market_jobs.backup)
            path = Path(news_archive.__file__).parent / "save.py"
            self.assertEqual(ast.parse(path.read_text(encoding="utf-8-sig")).body, [])
            return
        self.assertIsNotNone(market_jobs.backup)
        from news_archive import save as s
        from news_archive.index import index_rows
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        item=dict(src="sample",title="headline",ts=0,id="item",link="stub")
        with TemporaryDirectory() as root,patch.dict(s.STATE,saved=0,skipped=0), patch.object(s,"fetch",return_value=(b"<html>","text/html","stub")), \
             patch.object(s,"make_page",return_value=(b"preview",1,"sample")),patch.object(s,"real_link",side_effect=["stub",None]):
            self.assertEqual(s.save_item(root,item,False),"저장")
            s.save_item(root,dict(item,id="skip"),False)
            folder=s.folder_of(root,0)
            ok,skipped=index_rows(folder)
            self.assertEqual(Path(folder,ok["파일"]).read_bytes(),b"preview")
            self.assertEqual((skipped["파일"],skipped["id"]),("","skip"))
            self.assertEqual((s.STATE["saved"],s.STATE["skipped"]),(1,1))


class NewsArchiveLocationTests(unittest.TestCase):
    def test_location(self):
        import ast
        import main
        import market_jobs
        from pathlib import Path
        import news_archive
        if len(main.app.routes) == 81:
            self.assertIsNone(market_jobs.backup)
            path = Path(news_archive.__file__).parent / "location.py"
            self.assertEqual(ast.parse(path.read_text(encoding="utf-8-sig")).body, [])
            return
        self.assertIsNotNone(market_jobs.backup)
        from news_archive import location as m
        from tempfile import TemporaryDirectory
        from unittest.mock import Mock,patch
        stop=Mock()
        with TemporaryDirectory() as root,patch.dict(m.STATE),patch.object(m.shutil,"disk_usage") as usage:
            conf={"news_backup_dir":root}
            self.assertIsNone(m.ready_folder(dict(conf,news_backup=False),stop))
            stop.wait.assert_called_once_with(30)
            self.assertIsNone(m.ready_folder(conf,stop))
            stop.wait.assert_called_with(60)
            usage.assert_not_called()
            (Path(root)/m.MARKER).touch()
            usage.return_value.free=19e9
            self.assertIsNone(m.ready_folder(conf,stop))
            stop.wait.assert_called_with(120)
            usage.return_value.free=20e9
            self.assertEqual(m.ready_folder(conf,stop),root)


class NewsArchiveRotationTests(unittest.TestCase):
    def test_rotation(self):
        import ast
        import main
        import market_jobs
        from pathlib import Path
        import news_archive
        if len(main.app.routes) == 81:
            self.assertIsNone(market_jobs.backup)
            path = Path(news_archive.__file__).parent / "rotation.py"
            self.assertEqual(ast.parse(path.read_text(encoding="utf-8-sig")).body, [])
            return
        self.assertIsNotNone(market_jobs.backup)
        from news_archive import rotation as r
        from unittest.mock import patch
        seen={"new":1,"old":0}
        with patch.dict(r.STATE,saved=7,total_saved=15):
            self.assertEqual(r.rotate("old","old",1,seen),"old")
            self.assertEqual(r.STATE["saved"],7)
            self.assertEqual(r.rotate("old","today",3*86400+1,seen),"today")
            self.assertEqual(seen,{"new":1})
            self.assertEqual((r.STATE["saved"],r.STATE["total_saved"]),(0,15))


class NewsArchiveRestoreTests(unittest.TestCase):
    def test_restore(self):
        import ast
        import main
        import market_jobs
        from pathlib import Path
        import news_archive
        if len(main.app.routes) == 81:
            self.assertIsNone(market_jobs.backup)
            path = Path(news_archive.__file__).parent / "restore.py"
            self.assertEqual(ast.parse(path.read_text(encoding="utf-8-sig")).body, [])
            return
        self.assertIsNotNone(market_jobs.backup)
        from news_archive import restore as r
        from unittest.mock import patch
        seen={}
        with patch.dict(r.STATE,saved=0),patch.object(r,"index_rows",side_effect=[[{"id":"a"}],[{"id":"b"}],[{"결과":"저장"},{"결과":"거부"}]]) as read:
            r.restore_seen("folder",86400,seen)
            self.assertEqual(seen,{"a":86400,"b":86400})
            self.assertEqual(r.STATE["saved"],1)
            r.restore_seen("folder",86400,seen)
            self.assertEqual(read.call_count,3)


class NewsArchiveQueueTests(unittest.TestCase):
    def test_queue(self):
        import ast
        import main
        import market_jobs
        from pathlib import Path
        import news_archive
        if len(main.app.routes) == 81:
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
        import main
        import market_jobs
        from pathlib import Path
        import news_archive
        if len(main.app.routes) == 81:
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
        import main
        import market_jobs
        from pathlib import Path
        import news_archive
        if len(main.app.routes) == 81:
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
        import market_jobs,main,news_backup
        if len(main.app.routes)==81:
            self.assertIsNone(market_jobs.backup)
            self.assertFalse(hasattr(news_backup,"run"))
        else:
            from news_archive import state, worker
            self.assertIs(news_backup.STATE,state.STATE)
            self.assertIs(news_backup.run,worker.run)
