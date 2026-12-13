"""Keep prior builds and local deployment files out of the test application."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from run import source_files


class IsolatedSourceTests(unittest.TestCase):
    def test_select_only_current_inputs(self):
        with TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / ".dockerignore").write_text("/previous.py\n/old.html\n", encoding="utf-8")
            expected = {
                "main.py", "markets/routes.py", "ui/manifest.json", "ui/map/map.js",
                "ui/map/theme.css", "ui/map/entry.html", "access_control/forms/page.html", "atlas_assets/atlas_layers.json",
                "atlas_data/jp_tsunami/areas.json", "lab_catalog.json", "kma_catalog.json",
            }
            ignored = {
                "previous.py", "old.html", "local.json", "ui/local.json", "data/session.json",
                "data/example.py", "atlas_data/cache.py", "atlas_data/unlisted.json",
                ".venv/imported.py", "node_modules/example.py", "vendor/helper.py", ".ignored.py",
            }
            for name in expected | ignored:
                path = base / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b"")
            selected = [path.relative_to(base).as_posix() for path in source_files(base)]
            self.assertCountEqual(selected, expected)
