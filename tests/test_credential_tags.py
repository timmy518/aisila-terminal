import unittest


class CredentialTagsTests(unittest.TestCase):
    def test_credential_tags(self):
        from credential_tags import _key_tag
        self.assertEqual(_key_tag("sample"),_key_tag("sample"))
        self.assertNotEqual(_key_tag("sample"),_key_tag("changed"))
        self.assertEqual(len(_key_tag("sample")),32)
