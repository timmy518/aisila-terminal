import unittest


class VaultStoreMasterTests(unittest.TestCase):
    def test_master(self):
        import secret_vault as v
        from unittest.mock import patch
        from tempfile import TemporaryDirectory
        from pathlib import Path
        import os
        with TemporaryDirectory() as tmp:
            master = Path(tmp)/"scratch.key"
            store = Path(tmp)/"scratch.json"
            with patch.dict(os.environ,AISILA_MASTER_KEY_FILE=str(master),AISILA_VAULT_FILE=str(store)):
                self.assertEqual(Path(v.master_key_path()),master)
                self.assertEqual(Path(v.vault_path()),store)
                v.clear_cache()
                self.addCleanup(v.clear_cache)
                from vault_store import master as source
                with self.assertRaises(v.VaultError):
                    source._load_master_key()
                kid=v.init_master_key()
                self.assertEqual(source._load_master_key()[1],kid)
                with patch("builtins.open") as read:
                    self.assertEqual(source._load_master_key()[1],kid)
                    read.assert_not_called()


class VaultStoreAtomicTests(unittest.TestCase):
    def test_atomic(self):
        import secret_vault as v
        from unittest.mock import patch
        from tempfile import TemporaryDirectory
        from pathlib import Path
        import os
        with TemporaryDirectory() as tmp:
            master = Path(tmp)/"scratch.key"
            store = Path(tmp)/"scratch.json"
            with patch.dict(os.environ,AISILA_MASTER_KEY_FILE=str(master),AISILA_VAULT_FILE=str(store)):
                self.assertEqual(Path(v.master_key_path()),master)
                self.assertEqual(Path(v.vault_path()),store)
                v.clear_cache()
                self.addCleanup(v.clear_cache)
                from vault_store.atomic import _atomic_write_json
                import json
                _atomic_write_json(str(store),{"dummy":"임시"})
                with patch.object(os,"replace",side_effect=OSError("unavailable")):
                    with self.assertRaises(OSError):
                        _atomic_write_json(str(store),{"new":True})
                self.assertEqual(json.loads(store.read_text(encoding="utf-8")),{"dummy":"임시"})
                self.assertEqual(list(store.parent.iterdir()),[store])


class VaultStoreInitializeTests(unittest.TestCase):
    def test_initialize(self):
        import secret_vault as v
        from unittest.mock import patch
        from tempfile import TemporaryDirectory
        from pathlib import Path
        import os
        with TemporaryDirectory() as tmp:
            master = Path(tmp)/"scratch.key"
            store = Path(tmp)/"scratch.json"
            with patch.dict(os.environ,AISILA_MASTER_KEY_FILE=str(master),AISILA_VAULT_FILE=str(store)):
                self.assertEqual(Path(v.master_key_path()),master)
                self.assertEqual(Path(v.vault_path()),store)
                v.clear_cache()
                self.addCleanup(v.clear_cache)
                from vault_store.initialize import init_master_key
                kid=init_master_key()
                self.assertTrue(master.is_file())
                before=master.read_bytes()
                with self.assertRaises(v.VaultError):
                    init_master_key()
                self.assertTrue(master.read_bytes()==before)
                self.assertEqual(v.status()["key_id"],kid)
                self.assertFalse(store.exists())


class VaultStoreRotateTests(unittest.TestCase):
    def test_rotate(self):
        import secret_vault as v
        from unittest.mock import patch
        from tempfile import TemporaryDirectory
        from pathlib import Path
        import os
        with TemporaryDirectory() as tmp:
            master = Path(tmp)/"scratch.key"
            store = Path(tmp)/"scratch.json"
            with patch.dict(os.environ,AISILA_MASTER_KEY_FILE=str(master),AISILA_VAULT_FILE=str(store)):
                self.assertEqual(Path(v.master_key_path()),master)
                self.assertEqual(Path(v.vault_path()),store)
                v.clear_cache()
                self.addCleanup(v.clear_cache)
                from vault_store.rotate import rotate_master_key
                initial=v.init_master_key()
                with self.assertRaises(v.VaultError):
                    rotate_master_key()
                items={"a":"one","b":"two"}
                v.set_many(items)
                before,after,n=rotate_master_key()
                self.assertEqual((before,n),(initial,2))
                self.assertNotEqual(before,after)
                v.clear_cache()
                self.assertEqual(v.all_secret_values(),items)
                self.assertEqual(v.status()["key_id"],after)


class VaultStoreRotationIoTests(unittest.TestCase):
    def test_rotation_io(self):
        import secret_vault as v
        from unittest.mock import patch
        from tempfile import TemporaryDirectory
        from pathlib import Path
        import os
        with TemporaryDirectory() as tmp:
            master = Path(tmp)/"scratch.key"
            store = Path(tmp)/"scratch.json"
            with patch.dict(os.environ,AISILA_MASTER_KEY_FILE=str(master),AISILA_VAULT_FILE=str(store)):
                self.assertEqual(Path(v.master_key_path()),master)
                self.assertEqual(Path(v.vault_path()),store)
                v.clear_cache()
                self.addCleanup(v.clear_cache)
                from vault_store import rotation_io
                v.init_master_key()
                v.set_secret("dummy", "temporary test value")
                master_before, saved = master.read_bytes(), store.read_bytes()
                replace = os.replace
                def unavailable(a,b):
                    if Path(b)==master:
                        raise PermissionError("read-only test target")
                    return replace(a,b)
                with patch.object(os,"replace",side_effect=unavailable):
                    with self.assertRaises(PermissionError):
                        v.rotate_master_key()
                v.clear_cache()
                self.assertTrue(master.read_bytes()==master_before and store.read_bytes()==saved)
                self.assertEqual(v.get_secret("dummy",strict=True),"temporary test value")
                self.assertEqual(set(store.parent.iterdir()),{store,master})
                with patch.object(rotation_io,"_atomic_write_json",side_effect=OSError("sample")):
                    with self.assertRaises(OSError):
                        v.rotate_master_key()
                self.assertTrue(master.read_bytes()==master_before and store.read_bytes()==saved)
                self.assertEqual(set(store.parent.iterdir()),{store,master})
                def blocked(a,b):
                    if Path(b)==master or Path(a).suffix==".bak":
                        raise PermissionError("temporary test")
                    return replace(a,b)
                with patch.object(os,"replace",side_effect=blocked):
                    with self.assertRaises(v.VaultError):
                        v.rotate_master_key()
                backup, = store.parent.glob(".vault-rotate-*.bak")
                self.assertTrue(backup.read_bytes()==saved)
                self.assertNotIn(b"temporary test value",backup.read_bytes())
                self.assertEqual(set(store.parent.iterdir()),{master,store,backup})
