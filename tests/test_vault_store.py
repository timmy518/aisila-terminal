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


class VaultStoreFormatTests(unittest.TestCase):
    def test_format(self):
        import secret_vault as v
        from vault_store import format as f
        from datetime import datetime,timedelta
        self.assertIs(v.VaultError,f.VaultError)
        self.assertEqual((f.VERSION,f.ALGORITHM,f.KEY_BYTES,f.NONCE_BYTES),(1,"AES-256-GCM",32,12))
        self.assertNotEqual(f._aad("first"),f._aad("second"))
        self.assertEqual(f._aad("first"),b"aisila-vault:v1:first")
        self.assertEqual(datetime.fromisoformat(f._now_iso()).utcoffset(),timedelta(hours=9))


class VaultStorePathsTests(unittest.TestCase):
    def test_paths(self):
        import secret_vault as v
        from vault_store import paths as p
        from unittest.mock import patch
        from pathlib import Path
        self.assertIs(v.data_dir,p.data_dir)
        with patch.dict(p.os.environ,AISILA_MASTER_KEY_FILE=" sample.key ",AISILA_VAULT_FILE=" sample.json "):
            self.assertEqual(v.master_key_path(),"sample.key")
            self.assertEqual(v.vault_path(),"sample.json")
        with patch.dict(p.os.environ,AISILA_MASTER_KEY_FILE="",AISILA_VAULT_FILE="",TERMINAL_DATA_DIR=""),patch.object(p.os.path,"isfile",return_value=True):
            self.assertEqual(v.master_key_path(),p.CONTAINER_MASTER_PATH)
            self.assertEqual(Path(v.vault_path()),Path(p.BASE)/"data"/"secrets.enc.json")


class VaultStoreCacheTests(unittest.TestCase):
    def test_cache(self):
        import secret_vault as v
        from vault_store import cache as c
        from unittest.mock import patch
        with patch.dict(c._KEY_CACHE,key=object()), patch.dict(c._VAULT_CACHE,doc={"v":1}):
            self.assertIs(v.clear_cache,c.clear_cache)
            with c._LOCK:
                v.clear_cache()
            self.assertIsNone(c._KEY_CACHE["key"])
            self.assertIsNone(c._VAULT_CACHE["doc"])
            self.assertIsNone(c._VAULT_CACHE["stamp"])


class VaultStoreErrorsTests(unittest.TestCase):
    def test_errors(self):
        from vault_store import errors as e
        from unittest.mock import patch
        with patch.object(e,"_LAST_ERROR",""),patch("builtins.print") as output:
            for value in ("sample","sample","","sample"):
                e._record_error(value)
            self.assertEqual(output.call_count,2)


class VaultStoreKeysTests(unittest.TestCase):
    def test_keys(self):
        from vault_store import keys as k
        from secret_vault import VaultError
        import os,base64
        value=os.urandom(32)
        for data in (value,value.hex().encode(),b"hex:"+value.hex().encode(),base64.b64encode(value),b"base64:"+base64.b64encode(value)):
            self.assertTrue(k._parse_master_key(data)==value)
        self.assertEqual(len(k._key_fingerprint(value)),16)
        for data in (b"?",b"hex:ff",b"base64:AA=="):
            with self.assertRaises(VaultError):
                k._parse_master_key(data)


class VaultStoreEntriesTests(unittest.TestCase):
    def test_entries(self):
        from vault_store import entries as e
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        from secret_vault import VaultError
        import base64
        cipher=AESGCM(AESGCM.generate_key(bit_length=256))
        a,b=[e._encrypt_entry(cipher,"entry","시험") for _ in range(2)]
        self.assertTrue(a["n"]!=b["n"])
        self.assertEqual(e._decrypt_entry(cipher,"entry",a),"시험")
        data=bytearray(base64.b64decode(a["ct"]))
        data[0]^=1
        for name,entry in [("different",a),("entry",{}),("entry",dict(a,n="!")),("entry",dict(a,ct=base64.b64encode(data).decode()))]:
            with self.assertRaises(VaultError):
                e._decrypt_entry(cipher,name,entry)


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


class VaultStoreDocumentTests(unittest.TestCase):
    def test_document(self):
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
                from vault_store.document import _load_vault_doc
                import json
                self.assertIsNone(_load_vault_doc())
                for data in ("not json", "[]", json.dumps({"v":0,"alg":v.ALGORITHM,"keys":{}})):
                    store.write_text(data,encoding="utf-8")
                    with self.assertRaises(v.VaultError):
                        _load_vault_doc()
                store.write_text(json.dumps({"v":v.VERSION,"alg":v.ALGORITHM,"keys":{}}),encoding="utf-8")
                self.assertEqual(_load_vault_doc()["keys"],{})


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


class VaultStoreReadTests(unittest.TestCase):
    def test_read(self):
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
                from vault_store.read import get_secret,has_secret
                self.assertEqual(get_secret("",strict=True),"")
                with patch("builtins.print"):
                    self.assertFalse(has_secret("sample"))
                    with self.assertRaises(v.VaultError):
                        get_secret("sample",strict=True)
                v.init_master_key()
                self.assertFalse(has_secret("sample",strict=True))
                v.set_secret("sample"," demo ")
                self.assertEqual(get_secret("sample",strict=True),"demo")


class VaultStoreWriteTests(unittest.TestCase):
    def test_write(self):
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
                from vault_store import write as w
                v.init_master_key()
                self.assertEqual(w.set_many({"a":"임시 시험 문구","b":"other"}),2)
                self.assertNotIn("임시 시험 문구", store.read_text(encoding="utf-8"))
                self.assertEqual(w.delete_secret("b"),1)
                v.clear_cache()
                self.assertEqual(v.get_secret("a",strict=True),"임시 시험 문구")
                self.assertFalse(v.has_secret("b"))
                with self.assertRaises(ValueError):
                    w.set_many([])


class VaultStoreInspectValuesTests(unittest.TestCase):
    def test_inspect_values(self):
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
                from vault_store import inspect_values as scan
                v.init_master_key()
                self.assertEqual(scan.list_names(),[])
                self.assertEqual(scan.all_secret_values(),{})
                fixture={"z":"last","a":"first"}
                v.set_many(fixture)
                self.assertEqual(scan.list_names(),["a","z"])
                self.assertEqual(scan.all_secret_values(),fixture)


class VaultStoreSummaryTests(unittest.TestCase):
    def test_summary(self):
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
                from vault_store.summary import status
                self.assertFalse(status()["ok"])
                kid = v.init_master_key()
                v.set_secret("sample","synthetic-string")
                report=status()
                self.assertTrue(report["ok"])
                self.assertEqual(report["key_id"],kid)
                self.assertEqual(report["count"],1)
                self.assertNotIn("synthetic-string",str(report))
                self.assertFalse({"keys","ct","n"} & report.keys())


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


class VaultStoreInterfaceTests(unittest.TestCase):
    def test_interface(self):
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
                from vault_store import names,paths,read,write,rotate
                for m,n in [(names,"is_secret_key"),(paths,"master_key_path"),(read,"get_secret"),(write,"set_secret"),(rotate,"rotate_master_key")]:
                    self.assertIs(getattr(v,n),getattr(m,n))
                self.assertEqual(len(v.__all__),len(set(v.__all__)))
                self.assertTrue(all(hasattr(v,name) for name in v.__all__))
                v.init_master_key()
                v.set_secret("sample","local test")
                self.assertTrue(v.has_secret("sample",strict=True))
