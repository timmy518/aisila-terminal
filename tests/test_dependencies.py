"""Check imports in function bodies as well as imports that run during startup."""
import ast
from importlib.util import resolve_name
from pathlib import Path
import unittest

import main


def import_graph(root, include_lazy):
    paths = {}
    for path in root.rglob("*.py"):
        parts = path.relative_to(root).with_suffix("").parts
        name = ".".join(parts[:-1] if parts[-1] == "__init__" else parts)
        paths[name] = path
    graph = {}
    for name, path in paths.items():
        package = name if path.name == "__init__.py" else name.rpartition(".")[0]
        imports = set()
        todo = [ast.parse(path.read_bytes(), filename=str(path))]
        while todo:
            node = todo.pop()
            if isinstance(node, ast.Import):
                imports.update(item.name for item in node.names)
            elif isinstance(node, ast.ImportFrom):
                source = resolve_name("." * node.level + (node.module or ""), package)
                imports.add(source)
                imports.update(source + "." + item.name for item in node.names)
            elif not include_lazy and isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            todo.extend(ast.iter_child_nodes(node))
        graph[name] = imports.intersection(paths)
    return graph


def cyclic_modules(graph):
    result = set()
    for name, dependencies in graph.items():
        todo, seen = list(dependencies), set()
        while todo:
            dep = todo.pop()
            if dep == name:
                result.add(name)
                break
            if dep not in seen:
                seen.add(dep)
                todo.extend(graph[dep])
    return result


class DependencyTests(unittest.TestCase):
    def test_detector(self):
        self.assertEqual(cyclic_modules({"a": ["b"], "b": ["c"], "c": ["b"]}), {"b", "c"})
        self.assertEqual(cyclic_modules({"a": ["b"], "b": []}), set())

    def test_imports(self):
        root = Path(main.__file__).parent
        self.assertEqual(cyclic_modules(import_graph(root, False)), set())
        self.assertEqual(cyclic_modules(import_graph(root, True)), set())

    def test_region_providers(self):
        root = Path(main.__file__).parent
        self.assertNotIn("market", import_graph(root, True)["regions"])
