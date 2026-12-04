import unittest

from status_bridge import normalize_index, response, status_v1


class StatusBridgeTests(unittest.TestCase):
    def test_status_uses_snapshot(self):
        snapshot = b"OpenVPN CLIENT LIST\nROUTING TABLE\nGLOBAL STATS\nEND\n"
        self.assertEqual(response(b"status\n", snapshot), snapshot)

    def test_other_commands_are_rejected(self):
        self.assertTrue(response(b"kill client1\n", b"").startswith(b"ERROR:"))

    def test_invalid_snapshot_is_rejected(self):
        self.assertTrue(response(b"status\n", b"truncated").startswith(b"ERROR:"))

    def test_legacy_subject_uses_the_certificate_common_name(self):
        index = "V\t270821142658Z\t\t01\tunknown\t/C=CN/O=Test/CN=laptop/name=EasyRSA\n"
        self.assertEqual(normalize_index(index), "V\t270821142658Z\t\t01\tunknown\t/CN=laptop\n")

    def test_status_v2_preserves_client_and_routing_rows(self):
        report = ('TITLE,OpenVPN 2.5.11\nTIME,2026-12-04 10:30:00,0\n'
                  'CLIENT_LIST,laptop,192.0.2.10:2048,10.66.32.10,,12,34,2026-12-04 10:20:00,0\n'
                  'ROUTING_TABLE,10.66.32.10,laptop,192.0.2.10:2048,2026-12-04 10:29:00,0\nEND\n')
        converted = status_v1(report)
        self.assertIn('laptop,192.0.2.10:2048,12,34,2026-12-04 10:20:00\n', converted)
        self.assertIn('10.66.32.10,laptop,192.0.2.10:2048,2026-12-04 10:29:00\n', converted)

    def test_incomplete_status_v2_is_rejected(self):
        with self.assertRaises(ValueError):
            status_v1('TITLE,OpenVPN\nTIME,2026-12-04 10:30:00,0\n')
