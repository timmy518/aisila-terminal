import unittest


class ClaudeTranslationFilesTests(unittest.TestCase):
    def test_files(self):
        from claude_translation import files as f
        from unittest.mock import patch
        from tempfile import TemporaryDirectory
        from pathlib import Path
        self.assertEqual(Path(f.USAGE_FILE).parent,Path(f.data_dir()))
        self.assertTrue(f.stopped())
        with TemporaryDirectory() as d, patch.object(f,"STOP_FILE",str(Path(d)/"stop")):
            self.assertFalse(f.stopped())
            Path(f.STOP_FILE).touch()
            self.assertTrue(f.stopped())
