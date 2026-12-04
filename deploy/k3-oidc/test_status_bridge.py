import unittest

from status_bridge import response


class StatusBridgeTests(unittest.TestCase):
    def test_status_uses_snapshot(self):
        snapshot = b"OpenVPN CLIENT LIST\nROUTING TABLE\nGLOBAL STATS\nEND\n"
        self.assertEqual(response(b"status\n", snapshot), snapshot)

    def test_other_commands_are_rejected(self):
        self.assertTrue(response(b"kill client1\n", b"").startswith(b"ERROR:"))

    def test_invalid_snapshot_is_rejected(self):
        self.assertTrue(response(b"status\n", b"truncated").startswith(b"ERROR:"))
