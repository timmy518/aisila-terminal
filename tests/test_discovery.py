"""Ensure new test classes and methods never hide earlier regression tests."""
import ast
from pathlib import Path
import sys
import unittest


def declared_tests(tree):
    for cls in tree.body:
        if not isinstance(cls, ast.ClassDef):
            continue
        for method in cls.body:
            if isinstance(method, (ast.FunctionDef, ast.AsyncFunctionDef)) and method.name.startswith("test"):
                yield cls.name, method.name


class DiscoveryTests(unittest.TestCase):
    def test_declared_methods_are_discoverable(self):
        loader = unittest.defaultTestLoader
        for path in sorted(Path(__file__).parent.glob("test_*.py")):
            with self.subTest(source=path.name):
                module = sys.modules[path.stem]
                tree = ast.parse(path.read_bytes(), filename=str(path))
                cases = [node.name for node in tree.body if isinstance(node, ast.ClassDef)]
                self.assertEqual(len(set(cases)), len(cases), "duplicate test class")
                declared = list(declared_tests(tree))
                self.assertEqual(len(set(declared)), len(declared), "duplicate test method")
                for name, method in declared:
                    case = getattr(module, name)
                    self.assertTrue(issubclass(case, unittest.TestCase), name)
                    self.assertIn(method, loader.getTestCaseNames(case), f"{name}.{method}")
