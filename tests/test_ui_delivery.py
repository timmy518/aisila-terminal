"""Exercise rendered assets in the same order that a browser receives them."""
import json
from pathlib import Path
import shutil
import subprocess
import unittest

from ui import assets


class DeliveryTests(unittest.TestCase):
    def test_registered_entries(self):
        manifest = assets.check_manifest(json.loads(assets.MANIFEST.read_bytes()))
        declared = [path for sources in manifest.values() for path in sources]
        self.assertEqual(len(declared), len(set(declared)))
        observed = {
            path.relative_to(assets.UI).as_posix()
            for path in assets.UI.rglob("*") if path.suffix in {".js", ".css", ".html"}
        }
        self.assertEqual(observed, set(declared))
        for name in assets.ENTRIES:
            data = assets.content(name)
            self.assertTrue(data, name)
            self.assertNotIn(b"/* @include ", data, name)
            if name in manifest:
                self.assertGreater(len(manifest[name]), 1)

    @unittest.skipUnless(shutil.which("node"), "Install Node.js to exercise the JavaScript suite")
    def test_javascript(self):
        files = {name: assets.content(name).decode("utf-8-sig") for name in assets.ENTRIES}
        manifest = json.loads(assets.MANIFEST.read_bytes())
        parts = {
            path: (assets.UI / path).read_text(encoding="utf-8-sig")
            for group in manifest.values() for path in group
        }
        suite = Path(__file__).with_name("ui_behavior.js")
        result = subprocess.run(
            [shutil.which("node"), str(suite)],
            input=json.dumps({"files": files, "parts": parts}, ensure_ascii=False).encode(),
            capture_output=True, timeout=25,
        )
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace")[-1200:])

