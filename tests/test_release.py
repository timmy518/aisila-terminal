"""Keep release notes and the server version synchronized."""
import re
from pathlib import Path
import unittest

from version import __version__


class ReleaseTests(unittest.TestCase):
    def test_release_notes(self):
        base = Path(__file__).resolve().parents[1]
        histories = []
        for name in ("CHANGELOG.md", "CHANGELOG.ko.md"):
            text = (base / name).read_text(encoding="utf-8")
            entries = re.findall(r"^## (\d+\.\d+\.\d+) — (\d{4}-\d{2}-\d{2})$", text, re.M)
            versions = [v for v, _ in entries]
            self.assertEqual(versions[0], __version__)
            self.assertEqual(len(versions), len(set(versions)))
            numbers = [tuple(map(int, v.split("."))) for v in versions]
            initial = [patch for major, minor, patch in numbers if (major, minor) == (0, 1)]
            self.assertEqual(initial, list(reversed(range(max(initial) + 1))))
            self.assertEqual(numbers, sorted(numbers, reverse=True))
            histories.append(entries)
        self.assertEqual(*histories)

    def test_license(self):
        import hashlib
        base = Path(__file__).resolve().parents[1]
        # Canonical Apache License 2.0 text, allowing platform line endings.
        text = (base / "LICENSE").read_text(encoding="utf-8")
        self.assertEqual(hashlib.sha256(text.encode()).hexdigest(),
                         "cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30")
        for name in ("CHANGELOG.ko.md", "CHANGELOG.md"):
            self.assertIn("[Apache License 2.0](LICENSE)", (base / name).read_text(encoding="utf-8"))
