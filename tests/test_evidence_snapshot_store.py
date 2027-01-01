import unittest
import tempfile

from atgr.evidence_snapshot_store import EvidenceSnapshotStore


class TestEvidenceSnapshotStore(unittest.TestCase):

    def setUp(self):

        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        self.store = EvidenceSnapshotStore(
            self.temp.name
        )

    def test_round_trip(self):

        source = "Version 1 supports desktop export."

        result = self.store.put(source)

        self.assertEqual(
            self.store.load(result["sha256"]),
            source,
        )

    def test_unicode_exact_preservation(self):

        source = "\u7248\u672c\u4e00\r\nDesktop export."

        result = self.store.put(source)

        self.assertEqual(
            self.store.load(result["sha256"]),
            source,
        )

    def test_deduplication(self):

        first = self.store.put("Same evidence.")
        second = self.store.put("Same evidence.")

        self.assertEqual(
            first["sha256"],
            second["sha256"],
        )

        self.assertTrue(first["created"])
        self.assertFalse(second["created"])

    def test_changed_evidence_new_identity(self):

        first = self.store.put("Version 1.")
        second = self.store.put("Version 2.")

        self.assertNotEqual(
            first["sha256"],
            second["sha256"],
        )

    def test_corruption_detected(self):

        result = self.store.put("Original source.")
        digest = result["sha256"]

        self.store.path_for(digest).write_bytes(
            b"Modified source."
        )

        with self.assertRaisesRegex(
            ValueError,
            "integrity mismatch",
        ):
            self.store.load(digest)

        self.assertEqual(
            self.store.inspect(digest)["integrity"],
            "FAIL",
        )

    def test_missing_snapshot(self):

        digest = self.store.digest("Missing evidence.")

        result = self.store.inspect(digest)

        self.assertEqual(result["status"], "MISSING")
        self.assertEqual(result["integrity"], "UNKNOWN")

    def test_incorrect_expected_digest(self):

        with self.assertRaisesRegex(
            ValueError,
            "fingerprint mismatch",
        ):

            self.store.put(
                "Original source.",
                expected_digest="0" * 64,
            )

    def test_invalid_identifier(self):

        with self.assertRaises(ValueError):

            self.store.path_for("../outside")

    def test_empty_source_rejected(self):

        with self.assertRaises(ValueError):

            self.store.put(" ")

    def test_excessive_source_rejected(self):

        with self.assertRaises(ValueError):

            self.store.put("x" * 12001)

    def test_integrity_does_not_imply_authenticity(self):

        result = self.store.put("Unverified claim.")

        self.assertEqual(result["integrity"], "PASS")

        self.assertEqual(
            result["source_authenticity"],
            "NOT_ESTABLISHED",
        )


if __name__ == "__main__":
    unittest.main()
