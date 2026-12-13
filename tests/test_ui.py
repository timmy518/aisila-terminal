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
