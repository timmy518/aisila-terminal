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


class NewsArchiveTailTests(unittest.TestCase):
    def test_tail(self):
        import ast
        import main
        import market_jobs
        from pathlib import Path
        import news_archive
        if len(main.app.routes) == 81:
            self.assertIsNone(market_jobs.backup)
            path = Path(news_archive.__file__).parent / "tail.py"
            self.assertEqual(ast.parse(path.read_text(encoding="utf-8-sig")).body, [])
            return
        self.assertIsNotNone(market_jobs.backup)
        from news_archive.tail import _trim_tail
        rows = ["첫 문장입니다.","두 번째입니다.","세 번째입니다.","다른 기사 보기","안내"]
        self.assertEqual(_trim_tail(rows),rows[:3])
        self.assertEqual(_trim_tail(rows[2:]),rows[2:])


class NewsArchiveMarkupTests(unittest.TestCase):
    def test_markup(self):
        import ast
        import main
        import market_jobs
        from pathlib import Path
        import news_archive
        if len(main.app.routes) == 81:
            self.assertIsNone(market_jobs.backup)
            path = Path(news_archive.__file__).parent / "markup.py"
            self.assertEqual(ast.parse(path.read_text(encoding="utf-8-sig")).body, [])
            return
        self.assertIsNotNone(market_jobs.backup)
        from news_archive.markup import _soup
        raw = '<meta charset="utf-8"><p>한글'.encode()+b'\xff</p>'
        self.assertEqual(_soup(raw).p.text,"한글�")


class NewsArchiveSchemaTests(unittest.TestCase):
    def test_schema(self):
        import ast
        import main
        import market_jobs
        from pathlib import Path
        import news_archive
        if len(main.app.routes) == 81:
            self.assertIsNone(market_jobs.backup)
            path = Path(news_archive.__file__).parent / "schema.py"
            self.assertEqual(ast.parse(path.read_text(encoding="utf-8-sig")).body, [])
            return
        self.assertIsNotNone(market_jobs.backup)
        import json
        from news_archive.schema import _described
        from news_archive.markup import _soup
        body = "A"*310
        def as_script(data):
            return '<script type="application/ld+json">'+data+'</script>'
        raw = as_script("?")+as_script(json.dumps({"items":[{"articleBody":body}]}))
        self.assertEqual(_described(_soup(raw.encode())),body)
        self.assertEqual(_described(_soup(as_script('{"articleBody":"short"}').encode())),"")


class NewsArchiveFusionTests(unittest.TestCase):
    def test_fusion(self):
        import ast
        import main
        import market_jobs
        from pathlib import Path
        import news_archive
        if len(main.app.routes) == 81:
            self.assertIsNone(market_jobs.backup)
            path = Path(news_archive.__file__).parent / "fusion.py"
            self.assertEqual(ast.parse(path.read_text(encoding="utf-8-sig")).body, [])
            return
        self.assertIsNotNone(market_jobs.backup)
        from news_archive.fusion import _fusion
        import json
        parts = [{"type":"text","content":"<span>one</span>"},{"type":"image","content":"two"},{"type":"text","content":"three"}]
        self.assertEqual(_fusion("Fusion.globalContent="+json.dumps({"content_elements":parts})+";"),["one","three"])
        self.assertEqual(_fusion("Fusion.globalContent=?"),[])


class NewsArchiveNextDataTests(unittest.TestCase):
    def test_next_data(self):
        import ast
        import main
        import market_jobs
        from pathlib import Path
        import news_archive
        if len(main.app.routes) == 81:
            self.assertIsNone(market_jobs.backup)
            path = Path(news_archive.__file__).parent / "next_data.py"
            self.assertEqual(ast.parse(path.read_text(encoding="utf-8-sig")).body, [])
            return
        self.assertIsNotNone(market_jobs.backup)
        from news_archive.next_data import _next_data
        from news_archive.markup import _soup
        import json
        obj={"props":{"pageProps":{"articleView":{"contentArrange":[{"type":"text","content":"<p>one</p>"},None]}}}}
        page = '<script id="__NEXT_DATA__">'+json.dumps(obj)+'</script>'
        self.assertEqual(_next_data(_soup(page.encode())),["one"])
        self.assertEqual(_next_data(_soup(b"<p>none</p>")),[])


class NewsArchiveInnerTests(unittest.TestCase):
    def test_inner(self):
        import ast
        import main
        import market_jobs
        from pathlib import Path
        import news_archive
        if len(main.app.routes) == 81:
            self.assertIsNone(market_jobs.backup)
            path = Path(news_archive.__file__).parent / "inner.py"
            self.assertEqual(ast.parse(path.read_text(encoding="utf-8-sig")).body, [])
            return
        self.assertIsNotNone(market_jobs.backup)
        from news_archive.inner import _inner_text
        import json
        self.assertEqual(_inner_text(json.dumps({"articleInnerTextContent":'a\n"b"'},separators=(",",":"))),["a",'"b"'])
        self.assertEqual(_inner_text(r'{"articleInnerTextContent":"bad\q"}'),[])


class NewsArchiveBodyTests(unittest.TestCase):
    def test_body(self):
        import ast
        import main
        import market_jobs
        from pathlib import Path
        import news_archive
        if len(main.app.routes) == 81:
            self.assertIsNone(market_jobs.backup)
            path = Path(news_archive.__file__).parent / "body.py"
            self.assertEqual(ast.parse(path.read_text(encoding="utf-8-sig")).body, [])
            return
        self.assertIsNotNone(market_jobs.backup)
        from news_archive.body import body_lines
        self.assertEqual(body_lines(b"<html></html>"),([],"본문 없음"))
        line="검증을 위한 문장입니다. "*6
        raw='<meta charset="utf-8"><nav>탐색</nav><div id="articleBody">'+line+'</div>'
        lines,how=body_lines(raw.encode())
        self.assertEqual(lines,[line.strip()])
        self.assertIn("#articleBody",how)


class NewsArchiveTemplateTests(unittest.TestCase):
    def test_template(self):
        import ast
        import main
        import market_jobs
        from pathlib import Path
        import news_archive
        if len(main.app.routes) == 81:
            self.assertIsNone(market_jobs.backup)
            path = Path(news_archive.__file__).parent / "template.py"
            self.assertEqual(ast.parse(path.read_text(encoding="utf-8-sig")).body, [])
            return
        self.assertIsNotNone(market_jobs.backup)
        from news_archive.template import esc, PAGE
        self.assertEqual(esc('<"&>'),"&lt;&quot;&amp;&gt;")
        for field in ["__TITLE__","__BODY__","__SAVED__","__LINK__","__PHOTO__"]:
            self.assertIn(field,PAGE)


class NewsArchiveInlineTests(unittest.TestCase):
    def test_inline(self):
        import ast
        import main
        import market_jobs
        from pathlib import Path
        import news_archive
        if len(main.app.routes) == 81:
            self.assertIsNone(market_jobs.backup)
            path = Path(news_archive.__file__).parent / "inline.py"
            self.assertEqual(ast.parse(path.read_text(encoding="utf-8-sig")).body, [])
            return
        self.assertIsNotNone(market_jobs.backup)
        from news_archive.inline import image_uri
        import base64
        for value,kind in [(b"\x89PNG","image/png"),(b"GIF","image/gif"),(b"12345678WEBP","image/webp")]:
            head,body = image_uri(value,"").split(",")
            self.assertEqual(head,"data:"+kind+";base64")
            self.assertEqual(base64.b64decode(body),value)


class NewsArchivePicturesTests(unittest.TestCase):
    def test_pictures(self):
        import ast
        import main
        import market_jobs
        from pathlib import Path
        import news_archive
        if len(main.app.routes) == 81:
            self.assertIsNone(market_jobs.backup)
            path = Path(news_archive.__file__).parent / "pictures.py"
            self.assertEqual(ast.parse(path.read_text(encoding="utf-8-sig")).body, [])
            return
        self.assertIsNotNone(market_jobs.backup)
        from news_archive import pictures as p
        from unittest.mock import patch
        from app_paths import BASE
        self.assertEqual(Path(p.VENDOR),Path(BASE)/"vendor")
        with patch.object(p,"Image",object()), patch.object(p.subprocess,"run") as install:
            self.assertTrue(p.load_pillow(install=True))
            install.assert_not_called()


class NewsArchiveReduceTests(unittest.TestCase):
    def test_reduce(self):
        import ast
        import main
        import market_jobs
        from pathlib import Path
        import news_archive
        if len(main.app.routes) == 81:
            self.assertIsNone(market_jobs.backup)
            path = Path(news_archive.__file__).parent / "reduce.py"
            self.assertEqual(ast.parse(path.read_text(encoding="utf-8-sig")).body, [])
            return
        self.assertIsNotNone(market_jobs.backup)
        from news_archive import reduce as r
        from unittest.mock import patch
        sample=(b"not a photo","image/test")
        self.assertEqual(r.shrink(*sample,0),sample)
        with patch.object(r.pictures,"Image") as lib:
            lib.open.side_effect=ValueError()
            self.assertEqual(r.shrink(*sample,100),sample)


class NewsArchiveCoverTests(unittest.TestCase):
    def test_cover(self):
        import ast
        import main
        import market_jobs
        from pathlib import Path
        import news_archive
        if len(main.app.routes) == 81:
            self.assertIsNone(market_jobs.backup)
            path = Path(news_archive.__file__).parent / "cover.py"
            self.assertEqual(ast.parse(path.read_text(encoding="utf-8-sig")).body, [])
            return
        self.assertIsNotNone(market_jobs.backup)
        from news_archive import cover as c
        from unittest.mock import patch
        with patch.object(c,"fetch",side_effect=OSError("<test>")) as load:
            self.assertEqual(c.cover(b"<p>none</p>","sample",0),"")
            load.assert_not_called()
            out=c.cover(b'<meta property="og:image" content="picture">',"sample",0)
            self.assertIn("&lt;test&gt;",out)
            self.assertNotIn("<test>",out)


class NewsArchiveDocumentTests(unittest.TestCase):
    def test_document(self):
        import ast
        import main
        import market_jobs
        from pathlib import Path
        import news_archive
        if len(main.app.routes) == 81:
            self.assertIsNone(market_jobs.backup)
            path = Path(news_archive.__file__).parent / "document.py"
            self.assertEqual(ast.parse(path.read_text(encoding="utf-8-sig")).body, [])
            return
        self.assertIsNotNone(market_jobs.backup)
        from news_archive import document as d
        from unittest.mock import patch
        item = dict(title="<a>",src="A&B",ts=0)
        with patch.object(d,"cover",return_value=""),patch.object(d,"body_lines",side_effect=[(["<b>"],"sample"),([],"empty")]):
            first,n,how=d.make_page(item,b"", "stub")
            self.assertEqual((n,how),(1,"sample"))
            self.assertIn("&lt;a&gt;",first.decode())
            self.assertIn("<p>&lt;b&gt;</p>",first.decode())
            empty,n,_=d.make_page(item,b"", "stub")
            self.assertIn("본문 없이",empty.decode())


class NewsArchiveNamesTests(unittest.TestCase):
    def test_names(self):
        import ast
        import main
        import market_jobs
        from pathlib import Path
        import news_archive
        if len(main.app.routes) == 81:
            self.assertIsNone(market_jobs.backup)
            path = Path(news_archive.__file__).parent / "names.py"
            self.assertEqual(ast.parse(path.read_text(encoding="utf-8-sig")).body, [])
            return
        self.assertIsNotNone(market_jobs.backup)
        from news_archive.names import MARKER,RAW_DIR,INDEX,INDEX_COLS
        self.assertEqual(len({MARKER,RAW_DIR,INDEX}),3)
        self.assertTrue(INDEX.endswith(".csv"))
        self.assertEqual((len(INDEX_COLS),INDEX_COLS[-1]),(8,"id"))


class NewsArchiveIndexTests(unittest.TestCase):
    def test_index(self):
        import ast
        import main
        import market_jobs
        from pathlib import Path
        import news_archive
        if len(main.app.routes) == 81:
            self.assertIsNone(market_jobs.backup)
            path = Path(news_archive.__file__).parent / "index.py"
            self.assertEqual(ast.parse(path.read_text(encoding="utf-8-sig")).body, [])
            return
        self.assertIsNotNone(market_jobs.backup)
        from news_archive import index as i
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as folder:
            self.assertEqual(i.index_rows(folder),[])
            for code in ["A","B"]:
                i.index_add(folder, ["date","src","제목, 한글","link","file","ok",1,code])
            rows=i.index_rows(folder)
            self.assertEqual([r["id"] for r in rows],["A","B"])
            self.assertTrue(all(r["제목"]=="제목, 한글" for r in rows))


class NewsArchiveLinksTests(unittest.TestCase):
    def test_links(self):
        import ast
        import main
        import market_jobs
        from pathlib import Path
        import news_archive
        if len(main.app.routes) == 81:
            self.assertIsNone(market_jobs.backup)
            path = Path(news_archive.__file__).parent / "links.py"
            self.assertEqual(ast.parse(path.read_text(encoding="utf-8-sig")).body, [])
            return
        self.assertIsNotNone(market_jobs.backup)
        from news_archive.links import real_link
        self.assertEqual(real_link("sample"),"sample")
        self.assertIsNone(real_link("news.google.com/invalid"))


class NewsArchivePackingTests(unittest.TestCase):
    def test_packing(self):
        import ast
        import main
        import market_jobs
        from pathlib import Path
        import news_archive
        if len(main.app.routes) == 81:
            self.assertIsNone(market_jobs.backup)
            path = Path(news_archive.__file__).parent / "packing.py"
            self.assertEqual(ast.parse(path.read_text(encoding="utf-8-sig")).body, [])
            return
        self.assertIsNotNone(market_jobs.backup)
        import gzip,tarfile
        from news_archive import packing as p
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        with TemporaryDirectory() as root,patch.object(p.time,"time",return_value=86400),patch("builtins.print"):
            base=Path(root)/p.RAW_DIR
            for day in ("1970-01-01","1970-01-02"):
                temp=base/"임시"/day
                temp.mkdir(parents=True)
                (temp/"test.html.gz").write_bytes(gzip.compress(b"test"))
            p.pack_raw(root)
            packed = base/"1970"/"1970-01"/"1970-01-01.tar.xz"
            with tarfile.open(packed,"r:xz") as tar:
                self.assertEqual(tar.extractfile("test.html").read(),b"test")
            self.assertTrue((base/"임시"/"1970-01-02"/"test.html.gz").exists())
            self.assertFalse((base/"임시"/"1970-01-01").exists())


class NewsArchiveRawTests(unittest.TestCase):
    def test_raw(self):
        import ast
        import main
        import market_jobs
        from pathlib import Path
        import news_archive
        if len(main.app.routes) == 81:
            self.assertIsNone(market_jobs.backup)
            path = Path(news_archive.__file__).parent / "raw.py"
            self.assertEqual(ast.parse(path.read_text(encoding="utf-8-sig")).body, [])
            return
        self.assertIsNotNone(market_jobs.backup)
        from news_archive.raw import stage_raw,RAW_DIR
        from tempfile import TemporaryDirectory
        import gzip
        with TemporaryDirectory() as root:
            stage_raw(root,dict(src="A/B",ts=0,id="test"),b"sample")
            path=Path(root)/RAW_DIR/"임시"/"1970-01-01"/"A_B__test.html.gz"
            self.assertEqual(gzip.decompress(path.read_bytes()),b"sample")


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


class NewsArchivePhotoTests(unittest.TestCase):
    def test_photo(self):
        import ast
        import main
        import market_jobs
        from pathlib import Path
        import news_archive
        if len(main.app.routes) == 81:
            self.assertIsNone(market_jobs.backup)
            path = Path(news_archive.__file__).parent / "photo.py"
            self.assertEqual(ast.parse(path.read_text(encoding="utf-8-sig")).body, [])
            return
        self.assertIsNotNone(market_jobs.backup)
        from news_archive import photo as p
        from unittest.mock import patch
        with patch.dict(p.STATE),patch.object(p.pictures,"Image",None),patch.object(p.pictures,"load_pillow") as setup:
            self.assertEqual(p.photo_policy({"news_backup_photo_px":-1},False),(0,False))
            setup.assert_not_called()
            self.assertEqual(p.photo_policy({"news_backup_photo_px":"bad"},False),(1440,True))
            self.assertEqual(p.photo_policy({"news_backup_photo_px":960},True),(960,True))
            setup.assert_called_once_with(install=True)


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
