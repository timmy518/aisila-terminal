import unittest


class VaultStoreNamesTests(unittest.TestCase):
    def test_names(self):
        import secret_vault as v
        from vault_store import names as n
        self.assertIs(v.ALL_SECRET_KEYS,n.ALL_SECRET_KEYS)
        self.assertEqual(n.ALL_SECRET_KEYS,n.SETTINGS_SECRET_KEYS | n.ENV_SECRET_KEYS | n.AUTH_SECRET_KEYS)
        self.assertTrue(all(v.is_secret_key(k) for k in n.ALL_SECRET_KEYS))
        self.assertFalse(v.is_secret_key("theme"))
        self.assertTrue(v.is_secret_key("auth.secret"))
