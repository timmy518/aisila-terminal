"""Offline HTTP contract, startup and delivery checks for the terminal."""
import hashlib
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import auth
import claude_tr
import main
from edition import PUBLIC
from version import __version__
from fastapi.testclient import TestClient


class AppTests(unittest.TestCase):
    def test_routes_and_schema(self):
        routes = main.app.routes
        paths = [(r.path, method) for r in routes for method in r.methods]
        self.assertEqual(len(paths), len(set(paths)))
        self.assertIn(("/api/mkt/kmap/live", "GET"), paths)
        self.assertIn(("/api/mkt/atlas/layers", "GET"), paths)
        self.assertIn(("/api/mkt/stock/{sym}/options", "GET"), paths)
        self.assertIn(("/api/simulate", "POST"), paths)
        from fastapi.openapi.utils import get_openapi
        base = [r for r in routes if not r.path.startswith("/api/mkt/osint/")]
        extension = {(path, verb) for path, verb in paths if path.startswith("/api/mkt/osint/")}
        self.assertEqual(extension, {
            ("/api/mkt/osint/catalog", "GET"),
            ("/api/mkt/osint/contract", "POST"),
            ("/api/mkt/osint/schedule", "POST"),
            ("/api/mkt/osint/plans", "POST"),
            ("/api/mkt/osint/remove", "POST"),
            ("/api/mkt/osint/archive", "POST"),
            ("/api/mkt/osint/collections", "POST"),
            ("/api/mkt/osint/services", "GET"),
            ("/api/mkt/osint/lookup", "POST"),
        })
        # The new namespace is tested separately. Keep the original API contract intact.
        schema = get_openapi(title=main.app.title, version=main.app.version, routes=base)
        self.assertEqual(main.app.openapi()["info"]["version"], __version__)
        self.assertEqual(schema["info"]["version"], __version__)
        # Compare the complete contract, normalizing just the release identifier.
        schema["info"] = dict(schema["info"], version="0.1.0")
        digest = hashlib.sha256(json.dumps(schema, sort_keys=True).encode()).hexdigest()
        expected = {
            86: "8c93f2e3208795408f60bcb80794dbe3624321afe3b72b2b7907353b6a959ae3",
            81: "af479a881b365ec5718af28981f995f93a0098d58dcf5262f79b613b7c8d07d6",
        }
        count = 81 if PUBLIC else 86
        self.assertEqual(len(base), count)
        self.assertEqual(len(routes), count + len(extension))
        self.assertEqual(digest, expected[count])

    def test_auth_and_static_pages(self):
        client = TestClient(main.app, follow_redirects=False)
        self.addCleanup(client.close)
        self.assertEqual(client.get("/login").status_code, 200)
        self.assertEqual(client.get("/", headers={"accept": "text/html"}).status_code, 302)
        self.assertEqual(client.get("/api/mkt/status").status_code, 401)
        with patch("access_control.guard.state", side_effect=RuntimeError):
            self.assertEqual(client.get("/").status_code, 503)
        client.headers["X-Api-Token"] = auth._api_token()
        for page in ["/", "/cashflow", "/api/mkt/atlas/file/atlas.js", "/api/mkt/lab/file/lab.js"]:
            response = client.get(page)
            self.assertEqual(response.status_code, 200, page)
            self.assertTrue(response.content)
        self.assertEqual(client.get("/api/mkt/atlas/file/auth.py").status_code, 404)

    def test_catalog_and_translation_switch(self):
        root = Path(main.__file__).parent
        layers = json.loads((root / "atlas_assets/atlas_layers.json").read_text(encoding="utf-8-sig"))
        ids = [row["id"] for row in layers["layers"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(len(ids), 98 if PUBLIC else 104)
        self.assertTrue(claude_tr.stopped())


class EditionTests(unittest.TestCase):
    def test_pair_of_supplemental_files(self):
        from tempfile import TemporaryDirectory
        from edition import is_public
        with TemporaryDirectory() as directory:
            root = Path(directory)
            a = root / "atlas_data/jp_quake/points.json"
            b = root / "atlas_data/jp_tsunami/areas_nied.json"
            self.assertTrue(is_public(root))
            a.parent.mkdir(parents=True)
            a.touch()
            with self.assertRaisesRegex(AssertionError, "incomplete"):
                is_public(root)
            b.parent.mkdir(parents=True)
            b.touch()
            self.assertFalse(is_public(root))
            a.unlink()
            with self.assertRaisesRegex(AssertionError, "incomplete"):
                is_public(root)
