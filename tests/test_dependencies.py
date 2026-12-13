"""Test startup and lazy dependencies independently."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import main
from import_graph import cyclic_modules, import_graphs


class DependencyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.startup, cls.complete = import_graphs(Path(main.__file__).parent)

    def test_detector(self):
        self.assertEqual(cyclic_modules({"a": ["b"], "b": ["c"], "c": ["b"]}), {"b", "c"})
        self.assertEqual(cyclic_modules({"a": ["b"], "b": []}), set())

    def test_deferred_cycle_and_relative_imports(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            pkg = root / "pkg"
            pkg.mkdir()
            (pkg / "__init__.py").write_text("", encoding="utf-8")
            (pkg / "a.py").write_text("from . import b\n", encoding="utf-8")
            (pkg / "b.py").write_text("async def f():\n    from .a import value\n", encoding="utf-8")
            eager, complete = import_graphs(root)
            self.assertEqual(eager["pkg.a"], {"pkg", "pkg.b"})
            self.assertEqual(eager["pkg.b"], set())
            self.assertEqual(complete["pkg.b"], {"pkg.a"})
            self.assertEqual(cyclic_modules(eager), set())
            self.assertEqual(cyclic_modules(complete), {"pkg.a", "pkg.b"})

    def test_imports(self):
        self.assertEqual(cyclic_modules(self.startup), set())
        self.assertEqual(cyclic_modules(self.complete), set())

    def test_region_providers(self):
        self.assertIn("regions", self.complete)
        for name, imports in self.complete.items():
            if name == "regions" or name.startswith("regional."):
                self.assertNotIn("market", imports, name)
