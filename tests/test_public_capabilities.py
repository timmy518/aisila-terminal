from collections import Counter
from unittest import TestCase
from unittest.mock import patch
from public_sources import service
from public_sources.registry import PROVIDERS


class ReaderPolicyTests(TestCase):
    def test_capabilities_and_shared_budgets(self):
        with patch.object(service.secret_vault, "list_names", return_value=[]):
            rows=service.describe()["services"]
        groups=Counter(s.budget_group or s.name for s in PROVIDERS.values())
        self.assertEqual({r["name"] for r in rows},set(PROVIDERS))
        for r in rows:
            spec=PROVIDERS[r["name"]]
            self.assertEqual(r["hourly"],spec.per_hour)
            self.assertEqual(r["interval"],spec.spacing)
            self.assertEqual(r["sharing"],groups[spec.budget_group or spec.name]>1)
            if spec.budget_group:
                other=PROVIDERS[spec.budget_group]
                self.assertEqual((spec.spacing,spec.per_hour),(other.spacing,other.per_hour))
            if spec.vault_name:
                self.assertFalse(r["ready"])
