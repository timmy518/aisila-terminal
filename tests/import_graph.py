"""Compute both startup-only and complete local import graphs in one parse per file."""
import ast
from importlib.util import resolve_name


def _module_imports(tree, package):
    startup, deferred = set(), set()
    todo = [(tree, startup)]
    while todo:
        node, imports = todo.pop()
        if isinstance(node, ast.Import):
            imports.update(item.name for item in node.names)
        elif isinstance(node, ast.ImportFrom):
            source = resolve_name("." * node.level + (node.module or ""), package)
            imports.add(source)
            imports.update(source + "." + item.name for item in node.names)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            imports = deferred
        todo.extend((child, imports) for child in ast.iter_child_nodes(node))
    return startup, startup | deferred


def import_graphs(root):
    paths = {}
    for path in root.rglob("*.py"):
        parts = path.relative_to(root).with_suffix("").parts
        name = ".".join(parts[:-1] if parts[-1] == "__init__" else parts)
        paths[name] = path
    startup, complete = {}, {}
    for name, path in paths.items():
        package = name if path.name == "__init__.py" else name.rpartition(".")[0]
        tree = ast.parse(path.read_bytes(), filename=str(path))
        eager, all_imports = _module_imports(tree, package)
        startup[name] = frozenset(eager.intersection(paths))
        complete[name] = frozenset(all_imports.intersection(paths))
    return startup, complete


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
