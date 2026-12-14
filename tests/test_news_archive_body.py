import unittest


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
