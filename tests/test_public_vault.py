"""Exercise all source credentials with freshly generated, disposable test data."""
import json
import os
from pathlib import Path
import secrets
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import secret_vault
from vault_store.names import SOURCE_SECRET_KEYS
from public_sources import service, subscriptions
from public_sources.errors import SourceError
from public_sources.registry import PROVIDERS


class SourceKeysTests(TestCase):
    def test_round_trip_without_disclosing_values(self):
        self.assertEqual({s.vault_name for s in PROVIDERS.values() if s.vault_name}, SOURCE_SECRET_KEYS)
        with TemporaryDirectory() as folder:
            file = Path(folder) / "fixture.json"
            env = {"AISILA_VAULT_FILE":str(file),"AISILA_MASTER_KEY_FILE":str(Path(folder)/"sample.key"),
                   "AISILA_SOURCE_CONTRACTS":""}
            with patch.dict(os.environ, env):
                secret_vault.clear_cache()
                try:
                    self.assertEqual(Path(secret_vault.vault_path()),file)
                    self.assertEqual(Path(secret_vault.master_key_path()).parent, file.parent)
                    secret_vault.init_master_key()
                    table = {name:secrets.token_hex(21) for name in SOURCE_SECRET_KEYS}
                    secret_vault.set_many(table)
                    secret_vault.clear_cache()
                    result = service.describe()
                    exposed = json.dumps(result)+file.read_text(encoding="utf8")
                    for name,expected in table.items():
                        self.assertTrue(secret_vault.get_secret(name)==expected)
                        self.assertFalse(expected in exposed)
                    for row in result["services"]:
                        self.assertEqual(row["ready"],not row["contract"])
                        if row["credential"]:
                            self.assertFalse(row["schedule"])
                            with self.assertRaisesRegex(SourceError,"input"):
                                subscriptions.allowed(row["name"],next(iter(row["choices"] or ["probe"])))
                    self.assertEqual({p.name for p in PROVIDERS.values() if p.scheduled},
                                     {"gazette","statcan","nyc"})
                finally:
                    secret_vault.clear_cache()
