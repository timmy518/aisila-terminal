import unittest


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
