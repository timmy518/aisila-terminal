import unittest


class RelayUpgradeTests(unittest.TestCase):
    def test_only_report_the_code(self):
        from relay.upgrade import upgrade
        from unittest.mock import Mock
        for status, expected in ((b"401", "401"), (b"1010", "?"), (b"bad", "?")):
            sock = Mock()
            sock.recv.return_value = b"HTTP/1.1 " + status + b" reflected value\r\n\r\n"
            with self.assertRaises(ConnectionError) as failure:
                upgrade(sock, "example.invalid", "/")
            self.assertNotIn("reflected", str(failure.exception))
            self.assertTrue(str(failure.exception).endswith(expected))
        sock.recv.return_value = b"HTTP/1.1 101 Switching\r\n\r\ninitial"
        self.assertEqual(upgrade(sock, "example.invalid", "/"), b"initial")
