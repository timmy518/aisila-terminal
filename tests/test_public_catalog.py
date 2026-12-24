"""Offline directory integrity, original classifications and access boundaries."""
import json
from unittest import TestCase


from fastapi.testclient import TestClient
import main
from public_sources.catalog import catalog, validate


class CatalogTests(TestCase):
    def test_embedded_directory_matches_public_catalog(self):
        import base64
        import gzip
        import re
        from public_sources.snapshot import ASSET

        packed = re.fullmatch(r"// [^\n]+\nconst packedDirectory = '([A-Za-z0-9+/=]+)';\n", ASSET.read_text('utf-8'))
        self.assertIsNotNone(packed, "Regenerate the public directory with python -m public_sources.snapshot")
        self.assertEqual(json.loads(gzip.decompress(base64.b64decode(packed[1], validate=True))), catalog())

    def test_coverage(self):
        data = catalog()
        cards = data["cards"]
        self.assertEqual(len(cards), 555)
        self.assertEqual(sum(c["id"].startswith("D") for c in cards), 117)
        self.assertEqual(len(data["cases"]), 80)
        self.assertEqual(len(data["guides"]), 75)
        self.assertEqual(sum(r["count"] for r in data["safeguards"]), 1062)
        self.assertEqual(sum(bool(c.get("partners")) for c in cards), 515)
        self.assertEqual(sum(len(c.get("partners", [])) for c in cards), 1030)
        self.assertEqual(sum(bool(c.get("peer")) for c in cards), 44)
        self.assertEqual(sum(c["grade"] == "기존 재사용" for c in cards), 8)
        self.assertTrue(all(c["a"] and c["b"] and c["a"] != c["b"] for c in cards))
        self.assertFalse(any(c["id"].startswith("C19-") for c in cards))
        self.assertNotIn("://", json.dumps(cards))

    def test_destinations_are_click_only_and_declared(self):
        from public_sources.catalog import routes
        from unittest.mock import patch
        data = catalog()
        links = data["links"]
        self.assertEqual(set(links), {r["id"] for r in data["cards"] if r["grade"] != "상태 보류"})
        self.assertEqual(sum(not r["related"] for r in links.values()), 331)
        self.assertTrue(links["C42-13"]["related"])
        self.assertEqual(links["D153"], links["C60-15"])
        for url in ["http://example.org/", "https://name" + "@example.org/", "https://example.org/?q=value",
                    "https://192.0.2.1/", "javascript:alert(1)", "https://a.com/#abc"]:
            with patch("public_sources.catalog._read", return_value={"geo":url}):
                with self.assertRaises(ValueError):
                    routes([])

    def test_missing_or_circular_display_links(self):
        for cards in [[{"id": "a", "partners": ["a"]}], [{"id": "a", "peer": "b"}],
                      [{"id": "a", "partners": ["b"]}], [{"id": "a"}, {"id": "a"}]]:
            with self.assertRaises(ValueError):
                validate(cards, [])
        with self.assertRaises(ValueError):
            validate([], [{"id": "j", "ids": ["x", "x"]}])

    def test_requires_terminal_login(self):
        import auth
        client = TestClient(main.app, follow_redirects=False)
        self.addCleanup(client.close)
        path = "/api/mkt/osint/catalog"
        self.assertEqual(client.get(path).status_code, 401)
        client.headers["X-Api-Token"] = auth._api_token()
        catalog.cache_clear()
        resp = client.get(path)
        self.assertEqual(resp.status_code, 200)
        self.assertIn("private", resp.headers["cache-control"])
        self.assertEqual(resp.json(), catalog())
        self.assertEqual(client.get(path + "/arbitrary").status_code, 404)

    def test_suspended_sources_have_no_active_actions(self):
        from public_sources.registry import PROVIDERS
        data = catalog()
        suspended = {c["id"] for c in data["cards"] if c["grade"] == "상태 보류"}
        self.assertEqual(len(suspended),40)
        self.assertFalse(suspended.intersection(data["links"]))
        for spec in PROVIDERS.values():
            self.assertFalse(suspended.intersection([spec.card,*spec.aliases]))
        with self.assertRaises(ValueError):
            validate([{"id":"x","grade":"상태 보류","partners":["y"]},{"id":"y","grade":"ok"}],[])
