import unittest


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
