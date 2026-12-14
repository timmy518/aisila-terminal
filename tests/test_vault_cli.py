"""Exercise the real command line only against generated inputs in a private directory."""
from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from import_graph import cyclic_modules, import_graphs
import secret_vault


class VaultCommandTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.checkout = root = Path(temp.name)
        backend = root / "backend"
        backend.mkdir()
        src = Path(secret_vault.BASE)
        for name in ("app_paths.py", "secret_vault.py"):
            shutil.copyfile(src / name, backend / name)
        shutil.copytree(src / "vault_store", backend / "vault_store")
        tools = root / "tools"
        tools.mkdir()
        source = Path(__file__).resolve().parents[1] / "tools"
        names = [source / "vault_cli.py", *(source / "vault_commands").glob("*.py")]
        for path in names:
            target = tools / path.relative_to(source)
            target.parent.mkdir(exist_ok=True)
            shutil.copyfile(path, target)
        cls.cli = tools / "vault_cli.py"
        search = patch.object(sys, "path", [str(tools), *sys.path])
        search.start()
        cls.addClassCleanup(search.stop)
        cls.addClassCleanup(cls.unload, set(sys.modules))

    @staticmethod
    def unload(original):
        for name in sys.modules.keys() - original:
            if name == "vault_commands" or name.startswith("vault_commands."):
                sys.modules.pop(name, None)

    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.settings = self.root / "settings.json"
        self.auth = self.root / "auth.json"
        self.env = self.root / ".env"
        self.master = self.root / "test.key"
        self.vault = self.root / "vault.json"
        self.sample = secrets.token_hex(20)
        settings = patch.dict(
            os.environ,
            TERMINAL_DATA_DIR=str(self.root),
            AISILA_MASTER_KEY_FILE=str(self.master),
            AISILA_VAULT_FILE=str(self.vault),
            AISILA_ENV_FILE=str(self.env),
        )
        settings.start()
        self.addCleanup(settings.stop)
        self.output = io.StringIO()
        capture = redirect_stdout(self.output)
        capture.__enter__()
        self.addCleanup(capture.__exit__, None, None, None)
        self.addCleanup(secret_vault.clear_cache)

    def invoke(self, *args, success=True, value=""):
        result = subprocess.run(
            [sys.executable, "-I", "-B", str(self.cli), *args],
            cwd=self.root, input=value.encode(), capture_output=True, timeout=20,
        )
        self.assertFalse(self.sample.encode() in result.stdout + result.stderr)
        self.assertNotIn(b"Traceback", result.stderr)
        self.assertEqual(result.returncode == 0, success)
        return result.stdout

    def test_cli_round_trip(self):
        self.settings.write_text(json.dumps({"kma_key": self.sample, "theme": "dark"}))
        self.auth.write_text(json.dumps({"user": {"hash": "demo"}, "secret": self.sample}))
        self.env.write_text('DART_API_KEY="' + self.sample + '"\nTZ=Asia/Seoul\n')
        before = [p.read_bytes() for p in (self.settings, self.auth, self.env)]
        self.invoke("migrate", "--no-init", success=False)
        self.invoke("init")
        self.invoke("migrate")
        self.assertFalse(self.sample.encode() in self.vault.read_bytes())
        self.assertEqual(json.loads(self.invoke("status"))["count"], 3)
        self.invoke("del", "kma_key")
        self.invoke("scrub", success=False)
        self.assertTrue(before == [p.read_bytes() for p in (self.settings, self.auth, self.env)])
        self.invoke("set", "kma_key", "--stdin", value=self.sample)
        self.invoke("rotate")
        self.invoke("verify")
        self.assertIn(b"auth.secret", self.invoke("list"))
        self.invoke("scrub")
        self.assertEqual(json.loads(self.settings.read_bytes()), {"theme": "dark"})
        self.assertEqual(json.loads(self.auth.read_bytes()), {"user": {"hash": "demo"}})
        self.assertEqual(self.env.read_text(), "DART_API_KEY=\nTZ=Asia/Seoul\n")
        self.invoke("scrub")

    def test_command_dependencies(self):
        startup, complete = import_graphs(self.cli.parent)
        for graph in (startup, complete):
            self.assertFalse(cyclic_modules(graph))
        for name, deps in complete.items():
            if name.startswith("vault_commands"):
                self.assertNotIn("vault_cli", deps)

    def test_command_paths(self):
        from vault_commands import paths
        self.assertEqual(Path(paths._settings_file()), self.settings)
        self.assertEqual(Path(paths._auth_file()), self.auth)
        self.assertEqual(Path(paths._env_file()), self.env)
        with patch.dict(os.environ, AISILA_ENV_FILE="  "):
            self.assertEqual(Path(paths._env_file()), Path(secret_vault.BASE).parent / ".env")

    def test_read_environment(self):
        from vault_commands.env_file import _parse_env
        self.assertEqual(_parse_env(""), {})
        self.env.write_text("# keep\nOTHER = 'a=b'\ninvalid\n   OTHER=last\nEMPTY=\n")
        self.assertEqual(_parse_env(self.env.read_text()), {"OTHER": "last", "EMPTY": ""})

    def test_migration_sources(self):
        from vault_commands.sources import _collect_plaintext_sources
        self.settings.write_text(json.dumps({"kma_key": self.sample, "theme": "blue"}))
        self.env.write_text("DART_API_KEY=" + self.sample + "\nTZ=Asia/Seoul\n")
        self.auth.write_text(json.dumps({"user": {"hash": "demo"}, "mail": {"pass": self.sample}}))
        values, names = _collect_plaintext_sources()
        self.assertEqual(names, {"settings": ["kma_key"], "env": ["DART_API_KEY"], "auth": ["auth.mail_pass"]})
        self.assertTrue(set(values.values()) == {self.sample})
        self.assertFalse(self.output.getvalue())

    def test_write_interruption(self):
        from vault_commands.write import _atomic_write_text
        self.env.write_text("before")
        with patch("os.replace", side_effect=OSError):
            with self.assertRaises(OSError):
                _atomic_write_text(self.env, "after")
        self.assertEqual(self.env.read_text(), "before")
        self.assertEqual(list(self.root.iterdir()), [self.env])

    def test_require_matches(self):
        from vault_commands import checks
        with patch.object(secret_vault, "get_secret", side_effect=["", "other"]):
            with self.assertRaises(SystemExit) as error:
                checks.require_matches({"first": self.sample, "second": self.sample})
        self.assertIn("first", str(error.exception))
        self.assertIn("second", str(error.exception))
        self.assertFalse(self.sample in str(error.exception))
        with patch.object(secret_vault, "status", return_value={"ok": False, "error": "unavailable"}):
            with self.assertRaises(SystemExit):
                checks.require_vault()

    def test_settings_cleanup(self):
        from vault_commands.settings import clean_settings, selected_settings
        text = json.dumps({"theme": "한글", "kma_key": self.sample, "eco": 0, "ecos_key": ""})
        self.assertTrue(selected_settings(text) == {"kma_key": self.sample})
        cleaned, _ = clean_settings(text)
        self.assertEqual(json.loads(cleaned), {"theme": "한글", "eco": 0})
        self.assertIsNone(clean_settings(cleaned))
        self.assertIsNone(clean_settings("[]"))

    def test_auth_cleanup(self):
        from vault_commands.authentication import clean_auth, selected_auth
        other = {"user": {"hash": "demo"}, "mail": {"host": "local"}}
        data = dict(other, mail={"host": "local", "pass": self.sample}, api_token=self.sample)
        text = json.dumps(data)
        self.assertEqual(list(selected_auth(text)), ["auth.api_token", "auth.mail_pass"])
        clean, _ = clean_auth(text)
        self.assertEqual(json.loads(clean), other)
        self.assertIsNone(clean_auth(clean))
        self.assertEqual(selected_auth('{"mail": null}'), {})

    def test_environment_cleanup(self):
        from vault_commands.env_file import clean_env, selected_env
        text = '# comment\nDART_API_KEY = "' + self.sample + '"\nOTHER=a=b\nTZ=UTC'
        self.assertTrue(selected_env(text) == {"DART_API_KEY": self.sample})
        clean, _ = clean_env(text)
        self.assertEqual(clean, "# comment\nDART_API_KEY=\nOTHER=a=b\nTZ=UTC")
        self.assertIsNone(clean_env(clean))

    def test_cleanup_no_changes(self):
        from vault_commands import scrub
        self.settings.write_text('{"mode": "local"}')
        with patch.object(scrub, "require_vault"), patch.object(scrub, "_atomic_write_text") as write:
            scrub.cmd_scrub(None)
        write.assert_not_called()
        self.assertIn("이미 없습니다", self.output.getvalue())

    def test_migration_roundtrip_gate(self):
        from types import SimpleNamespace
        from vault_commands import migrate
        self.master.write_text("unused")
        self.settings.write_text(json.dumps({"kma_key": self.sample}))
        before = self.settings.read_bytes()
        with patch.object(secret_vault, "set_many", return_value=1), \
             patch.object(secret_vault, "get_secret", return_value="other") as read:
            with self.assertRaises(SystemExit) as error:
                migrate.cmd_migrate(SimpleNamespace(no_init=True))
        read.assert_called_once_with("kma_key", strict=True)
        self.assertTrue(before == self.settings.read_bytes())
        self.assertFalse(self.sample in str(error.exception))

    def test_entry_count_check(self):
        from vault_commands import inspection
        with patch.object(secret_vault, "list_names", return_value=["item"]), \
             patch.object(secret_vault, "all_secret_values", return_value=[]), \
             patch.object(secret_vault, "status", return_value={"ok": True}):
            with self.assertRaises(SystemExit):
                inspection.cmd_verify(None)
        self.assertFalse(self.output.getvalue())

    def test_hidden_input(self):
        from types import SimpleNamespace
        from vault_commands import entries
        with patch.object(entries.getpass, "getpass", return_value=self.sample), \
             patch.object(secret_vault, "set_secret") as save, \
             patch.object(secret_vault, "delete_secret") as delete:
            entries.cmd_set(SimpleNamespace(name=" kma_key ", stdin=False))
            self.assertTrue(save.call_args.args == ("kma_key", self.sample))
            with self.assertRaises(SystemExit):
                entries.cmd_del(SimpleNamespace(name=" "))
            delete.assert_not_called()
        self.assertFalse(self.sample in self.output.getvalue())

    def test_master_commands(self):
        from types import SimpleNamespace
        from vault_commands import master
        with patch.object(secret_vault, "init_master_key", return_value="first") as init, \
             patch.object(secret_vault, "rotate_master_key", return_value=("first", "second", 2)):
            master.cmd_init(SimpleNamespace(force=False))
            init.assert_called_once_with(overwrite=False)
            master.cmd_rotate(None)
        self.assertIn("first", self.output.getvalue())
        self.assertIn("second", self.output.getvalue())

    def test_concurrent_change_before_cleanup(self):
        from vault_commands import scrub
        self.settings.write_text(json.dumps({"kma_key": self.sample}))
        self.env.write_text("DART_API_KEY=" + self.sample + "\n")
        before = self.settings.read_bytes()
        edited = "DART_API_KEY=edited\n"

        def read(name, strict):
            self.assertTrue(strict)
            if name == "DART_API_KEY":
                self.env.write_text(edited)
            return self.sample

        with patch.object(scrub, "require_vault"), patch.object(secret_vault, "get_secret", side_effect=read):
            with self.assertRaises(SystemExit):
                scrub.cmd_scrub(None)
        self.assertTrue(self.settings.read_bytes() == before)
        self.assertEqual(self.env.read_text(), edited)
        self.assertFalse(self.sample in self.output.getvalue())

    def test_change_just_before_replace(self):
        from vault_commands.snapshot import Snapshot
        from vault_commands.write import _atomic_write_text
        self.env.write_text(self.sample)
        source = Snapshot.read(self.env)
        self.assertFalse(self.sample in repr(source))
        self.env.write_text("edited")
        with self.assertRaises(SystemExit):
            _atomic_write_text(self.env, "new", expected=source)
        self.assertEqual(self.env.read_text(), "edited")
        self.assertEqual(list(self.root.iterdir()), [self.env])

    def test_unreadable_snapshot(self):
        from vault_commands.snapshot import Snapshot
        self.env.write_bytes(b"\xff")
        source = Snapshot.read(self.env)
        with self.assertRaises(SystemExit):
            source.text()
        self.env.unlink()
        with self.assertRaises(SystemExit):
            source.require_unchanged()

    def test_conflicting_definitions(self):
        from vault_commands import scrub
        self.settings.write_text(json.dumps({"kma_key": self.sample}))
        self.env.write_text("DART_API_KEY=" + self.sample + "\nDART_API_KEY=last\n")
        original = [p.read_bytes() for p in (self.settings, self.env)]
        with patch.object(scrub, "require_vault"), patch.object(secret_vault, "get_secret") as lookup:
            with self.assertRaises(SystemExit) as error:
                scrub.cmd_scrub(None)
            lookup.assert_not_called()
        self.assertTrue(original == [p.read_bytes() for p in (self.settings, self.env)])
        self.assertFalse(self.sample in str(error.exception))

    def test_conflicting_nested_auth_fields(self):
        from vault_commands.input_checks import require_unambiguous
        for invalid in ('{"mail": {"pass": "a", "pass": "b"}}', '{"entry":1,"entry":2}', '{'):
            with self.assertRaises(SystemExit):
                require_unambiguous({"auth": invalid})
        require_unambiguous({"env": "OTHER=a\nOTHER=b\nDART_API_KEY='same'\nDART_API_KEY=same"})

    def test_cleanup_preserves_permissions(self):
        from vault_commands.write import _atomic_write_text
        import stat
        self.env.write_text("before")
        self.env.chmod(0o600)
        before = stat.S_IMODE(self.env.stat().st_mode)
        _atomic_write_text(self.env, "updated")
        self.assertEqual(self.env.read_text(), "updated")
        self.assertEqual(stat.S_IMODE(self.env.stat().st_mode), before)
        self.assertEqual(list(self.root.iterdir()), [self.env])

    def test_invalid_secret_types(self):
        from vault_commands import scrub
        from vault_commands.input_checks import require_unambiguous
        for invalid in (0, False, [], {}, 10):
            self.settings.write_text(json.dumps({"kma_key": invalid, "theme": "dark"}))
            original = self.settings.read_bytes()
            with patch.object(scrub, "require_vault"), self.assertRaises(SystemExit):
                scrub.cmd_scrub(None)
            self.assertEqual(original, self.settings.read_bytes())
            with self.assertRaises(SystemExit):
                require_unambiguous({"auth": json.dumps({"mail": {"pass": invalid}})})
        require_unambiguous({"settings": '{"kma_key": null, "show": false, "price": 0}'})
