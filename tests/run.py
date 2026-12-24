"""Run with python -B tests/run.py. Only import app code in a disposable directory."""
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import socket
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / "backend"


CATALOGS = {
    "public_sources/cards.json", "public_sources/cases.json",
    "public_sources/destinations.json",
    "public_sources/guides.json", "public_sources/safeguards.json",
    "atlas_assets/atlas_layers.json", "kma_catalog.json", "lab_catalog.json", "ui/manifest.json",
    "atlas_data/jp_tsunami/areas.json", "atlas_data/jp_tsunami/areas_nied.json",
    "atlas_data/jp_quake/points.json",
}


def source_files(base=SOURCE):
    """Build a test instance from current modules and declared, static inputs."""
    # Only literal, root-relative exclusions describe files kept for a previous container.
    retired = {line[1:] for line in (base / ".dockerignore").read_text(encoding="utf-8").splitlines()
               if line.startswith("/") and not line.endswith("/")}
    skip = {"vendor", "data", "__pycache__", "atlas_data", "@eaDir", "venv", "node_modules"}
    for folder, dirs, files in os.walk(base):
        dirs[:] = [d for d in dirs if d not in skip and not d.startswith(".")
                   and not (Path(folder) / d).is_symlink()]
        for name in files:
            path = Path(folder) / name
            key = path.relative_to(base).as_posix()
            if key in retired or name.startswith(".") or path.is_symlink():
                continue
            if path.suffix == ".py" or (key.startswith(("ui/", "access_control/forms/")) and path.suffix in {".js", ".css", ".html"}):
                yield path
    for key in sorted(CATALOGS):
        path = base / key
        if path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(base.resolve()):
            yield path


def _copy_source(pair):
    source, target = pair
    # A separate file lets a test change its own copy without touching the checkout.
    with target.open("xb") as out:
        out.write(source.read_bytes())


def copy_sources(base, root):
    pairs = [(p, root / p.relative_to(base)) for p in source_files(base)
             if p.is_file() and not p.is_symlink()]
    for directory in {target.parent for _, target in pairs}:
        directory.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        # Wait for every write and propagate errors before importing the application.
        for _ in pool.map(_copy_source, pairs):
            pass


def isolated_app(root):
    # Do not copy a deployment's settings, login data, caches, or vault.
    copy_sources(SOURCE, root)
    data = root / "data"
    data.mkdir()
    (data / "claude_off.json").write_text("{}")
    return {
        "TERMINAL_DATA_DIR": str(data),
        "AISILA_MASTER_KEY_FILE": str(data / "test.key"),
        "AISILA_VAULT_FILE": str(data / "secrets.enc.json"),
    }


def run():
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        env = isolated_app(root)
        sys.path.insert(0, str(root))
        connect = socket.socket.connect
        attempted = []

        def only_local(sock, address):
            if isinstance(address, tuple) and address[0] in {"127.0.0.1", "::1"}:
                return connect(sock, address)
            attempted.append(True)
            raise AssertionError("network disabled")

        with patch.dict(os.environ, env), patch.object(
            socket.socket, "connect", only_local
        ):
            import secret_vault
            secret_vault.init_master_key()
            with patch.object(threading.Thread, "start") as started:
                import main
            if started.call_count:
                raise AssertionError("application import started a worker")
            tests = unittest.defaultTestLoader.discover(str(HERE))
            result = unittest.TextTestRunner(verbosity=1).run(tests)
            print(f"{len(main.app.routes)} routes, {started.call_count} workers intercepted at import")
            if attempted:
                raise AssertionError("unexpected outbound call")
            return result.wasSuccessful()


if __name__ == "__main__":
    sys.exit(0 if run() else 1)

