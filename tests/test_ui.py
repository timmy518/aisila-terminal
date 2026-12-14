import unittest


class UiAssetsTests(unittest.TestCase):
    def test_assets(self):
        from ui import assets as a
        from unittest.mock import patch
        from pathlib import Path
        from tempfile import TemporaryDirectory
        import json
        for malformed in (
            {"not-allowed": ["test/a.js"]}, {"lab.js": []},
            {"lab.js": ["../data/private.json"]}, {"lab.js": ["test/a.css"]},
            {"lab.js": ["test/a.js", "test/a.js"]}, {"lab.js": ["/test/a.js"]},
        ):
            with self.assertRaises(ValueError):
                a.check_manifest(malformed)
        with self.assertRaises(FileNotFoundError):
            a.content("../main.py")
        self.assertIsNone(a.page("lab.js"))
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "manifest.json"
            path.write_text(json.dumps({"terminal.html": ["test/first.html", "test/last.js"]}))
            (root / "test").mkdir()
            (root / "test/first.html").write_bytes(b"start\r\n/* @include test/last.js */")
            last = root / "test/last.js"
            last.write_bytes(b"1")
            with patch.object(a, "UI", root.resolve()), patch.object(a, "MANIFEST", path):
                self.assertEqual(a.content("terminal.html"), b"start\r\n1")
                last.write_bytes(b"22")
                self.assertEqual(a.page("terminal.html"), "start\n22")
                last.unlink()
                self.assertIsNone(a.page("terminal.html"))


class UiPagesTests(unittest.TestCase):
    def test_pages(self):
        import asyncio
        from ui import pages as p
        from ui.assets import page
        from unittest.mock import patch
        self.assertEqual(asyncio.run(p.get_terminal_page()), page("terminal.html"))
        self.assertEqual(asyncio.run(p.get_index_page()), page("index.html"))
        with patch.object(p, "page", side_effect=[None, "fallback"]):
            self.assertEqual(asyncio.run(p.get_terminal_page()), "fallback")


class UiStaticTests(unittest.TestCase):
    def test_static(self):
        from ui.assets import ATLAS, LAB, content
        from ui.static import asset_response
        from fastapi import HTTPException
        for names, atlas in ((LAB, False), (ATLAS, True)):
            for name in names:
                response = asset_response(name, atlas=atlas)
                self.assertEqual(response.body, content(("atlas_assets/" if atlas else "") + name))
                self.assertEqual(response.headers["Cache-Control"], "no-cache")
                self.assertIn("text/css" if name.endswith(".css") else "javascript", response.headers["Content-Type"])
            for name in ["unknown.js", "../main.py", "lab_internal.js", "atlas_internal.js", "atlas.js" if not atlas else "lab.js"]:
                with self.assertRaises(HTTPException) as error:
                    asset_response(name, atlas=atlas)
                self.assertEqual(error.exception.status_code, 404)


class UiExportTests(unittest.TestCase):
    def test_export(self):
        from ui.assets import ENTRIES, content
        from ui.export import export
        from pathlib import Path
        from tempfile import TemporaryDirectory
        import shutil
        import subprocess
        with TemporaryDirectory() as tmp:
            out = Path(tmp) / 'build'
            export(out)
            self.assertEqual({p.relative_to(out).as_posix() for p in out.rglob('*') if p.is_file()}, set(ENTRIES))
            for key in ENTRIES:
                self.assertEqual((out / key).read_bytes(), content(key))
            with self.assertRaises(FileExistsError):
                export(out)
            if shutil.which("node"):
                test = ("const f = require('./lab_formula.js'); require('./lab_formula2.js');"
                        "if (f.FUNCS.length !== 171 || f.run('1+2', {}) !== 3) process.exit(1);")
                subprocess.run([shutil.which("node"), "-e", test], cwd=out, timeout=10, check=True)


class UiRegistryTests(unittest.TestCase):
    def test_registry(self):
        from ui.registry import _parse, check_manifest, ENTRIES
        from ui import assets
        self.assertEqual(len(ENTRIES), 12)
        self.assertIs(assets.check_manifest, check_manifest)
        self.assertEqual(_parse(b'{"lab.js":["lab/entry.js","lab/view.js"]}')["lab.js"][1], "lab/view.js")
        for bad in (
            {"lab.js": ["lab/entry.js", "lab/view.css"]},
            {"lab.js": ["lab/entry.js", "lab/entry.js"]},
            {"lab.js": ["lab/entry.js", "lab/../private.js"]},
            {"unlisted.js": ["lab/entry.js", "lab/view.js"]},
        ):
            with self.assertRaises(ValueError):
                check_manifest(bad)


class UiStorageTests(unittest.TestCase):
    def test_storage(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from ui.storage import read_fragment
        with TemporaryDirectory() as folder:
            base = Path(folder).resolve()
            root = base / "ui"
            root.mkdir()
            f = root / "demo.js"
            f.write_bytes(b"one")
            self.assertEqual(read_fragment(root, f.name), b"one")
            f.write_bytes(b"next")
            self.assertEqual(read_fragment(root, f.name), b"next")
            with self.assertRaises(ValueError):
                read_fragment(root, "../demo.js")


class UiAssemblyTests(unittest.TestCase):
    def test_assembly(self):
        from ui.assembly import assemble
        parts = {"a": b"start\r\n/* @include b */\r\n/* @include c */", "b": b"B\n", "c": b"C"}
        self.assertEqual(assemble(["a", "b", "c"], parts.__getitem__), b"start\r\nB\nC")
        for bad in (["a", "c", "b"], ["a", "b"], ["a", "b", "c", "d"]):
            with self.assertRaises(ValueError):
                assemble(bad, parts.__getitem__)


class UiMissingEntryTests(unittest.TestCase):
    def test_missing_entry(self):
        from ui import assets
        from unittest.mock import patch
        with patch.object(assets, "_parse", return_value={}):
            with self.assertRaises(FileNotFoundError):
                assets.content("lab.js")
            self.assertIsNone(assets.page("terminal.html"))


class UiAssetsPublicTests(unittest.TestCase):
    def test_exports(self):
        import ui.assets as module
        for name in ["ATLAS", "ENTRIES", "LAB", "PAGES", "UI", "MANIFEST", "check_manifest", "content", "page"]:
            self.assertIn(name, module.__all__)
            self.assertTrue(hasattr(module, name))


class PageWorkerTests(unittest.TestCase):
    def test_page_reads_do_not_hold_the_event_loop(self):
        import asyncio
        from threading import get_ident
        from unittest.mock import patch
        from ui import pages

        async def check():
            loop_thread = get_ident()
            calls = []

            def read(name):
                self.assertNotEqual(get_ident(), loop_thread)
                calls.append(name)
                return "sample" if name == "index.html" else None

            with patch.object(pages, "page", read):
                self.assertEqual(await pages.get_terminal_page(), "sample")
                self.assertEqual(await pages.get_index_page(), "sample")
            self.assertEqual(calls, ["terminal.html", "index.html", "index.html"])
            with patch.object(pages, "page", return_value=None):
                self.assertEqual(await pages.get_terminal_page(), "<h1>index.html Not Found</h1>")
                self.assertEqual(await pages.get_index_page(), "<h1>index.html Not Found</h1>")

        asyncio.run(check())
