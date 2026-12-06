import json
import tempfile
import unittest

from pathlib import Path

from atgr.evidence_knowledge_compiler import (
    EvidenceKnowledgeCompiler,
)

from atgr.persistent_knowledge_service import (
    PersistentKnowledgeService,
)


class TestEvidencePersistenceLifecycle(unittest.TestCase):

    def setUp(self):

        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        root = Path(self.temp.name)

        self.registry_dir = root / "registry"
        self.evidence_dir = root / "evidence"

        self.service = PersistentKnowledgeService(
            self.registry_dir,
            evidence_directory=self.evidence_dir,
        )

        self.payload = {
            "domain": "synthetic_test",
            "claim_id": "FEATURE",
            "claim": "The feature is available.",
            "attributes": {
                "platform": ["desktop", "mobile"],
            },
            "versions": ["v1", "v2"],
            "sources": [
                {
                    "source_id": "S1",
                    "reference": "Desktop documentation",
                    "text": "Desktop supports the feature.",
                },
                {
                    "source_id": "S2",
                    "reference": "Mobile documentation",
                    "text": "Mobile does not support the feature.",
                },
            ],
            "assertions": [
                {
                    "assertion_id": "A1",
                    "version": "v1",
                    "conditions": {"platform": "desktop"},
                    "outcome": "SUPPORTED",
                    "source_id": "S1",
                    "quote": "Desktop supports the feature.",
                },
                {
                    "assertion_id": "A2",
                    "version": "v1",
                    "conditions": {"platform": "mobile"},
                    "outcome": "UNSUPPORTED",
                    "source_id": "S2",
                    "quote": "Mobile does not support the feature.",
                },
            ],
        }

        self.compiled = EvidenceKnowledgeCompiler().construct(
            self.payload
        )

        self.model = self.compiled["model"]
        self.sources = self.payload["sources"]

    def register(self, sources=None):

        return self.service.register({
            "model": self.model,
            "sources": (
                self.sources if sources is None else sources
            ),
        })

    def test_complete_registration(self):

        result = self.register()

        self.assertEqual(
            result["evidence_integrity"], "PASS"
        )

        report = result["evidence_snapshot_report"]

        self.assertTrue(report["complete"])
        self.assertEqual(report["source_count"], 2)
        self.assertEqual(report["available_count"], 2)

        for source in self.sources:

            digest = self.model["evidence_manifest"][
                source["source_id"]
            ]

            self.assertEqual(
                self.service.snapshots.load(digest),
                source["text"],
            )

    def test_missing_source_collection_rejected(self):

        with self.assertRaisesRegex(
            ValueError, "requires all source documents"
        ):
            self.service.register({
                "model": self.model,
            })

        self.assertEqual(
            self.service.catalogue()["models"], []
        )

    def test_partial_source_collection_rejected(self):

        with self.assertRaisesRegex(
            ValueError, "does not match evidence manifest"
        ):
            self.register(self.sources[:1])

        self.assertEqual(
            self.service.catalogue()["models"], []
        )

    def test_duplicate_source_rejected(self):

        with self.assertRaisesRegex(
            ValueError, "Duplicate snapshot source"
        ):
            self.register([
                self.sources[0],
                self.sources[0],
            ])

        self.assertEqual(
            self.service.catalogue()["models"], []
        )

    def test_unknown_source_rejected(self):

        unknown = {
            "source_id": "S3",
            "text": "Unknown document.",
        }

        with self.assertRaisesRegex(
            ValueError, "Source not bound to model"
        ):
            self.register([
                self.sources[0],
                unknown,
            ])

        self.assertEqual(
            self.service.catalogue()["models"], []
        )

    def test_fingerprint_mismatch_rejected(self):

        modified = [
            dict(source) for source in self.sources
        ]

        modified[1]["text"] = "Modified document."

        with self.assertRaisesRegex(
            ValueError, "Source fingerprint mismatch"
        ):
            self.register(modified)

        self.assertEqual(
            self.service.catalogue()["models"], []
        )

    def test_failed_registration_does_not_register_model(self):

        with self.assertRaises(ValueError):
            self.service.register({
                "model": self.model,
                "sources": [],
            })

        self.assertEqual(
            self.service.catalogue()["models"], []
        )

    def test_restart_restores_evidence_and_reasoning(self):

        request = {
            "version": "v1",
            "facts": {"platform": "desktop"},
        }

        inline = self.service.analyze({
            **request,
            "model": self.model,
        })

        record = self.register()
        model_id = record["model_id"]

        reopened = PersistentKnowledgeService(
            self.registry_dir,
            evidence_directory=self.evidence_dir,
        )

        restored = reopened.retrieve({
            "model_id": model_id,
            "include_evidence": True,
        })

        self.assertEqual(restored["integrity"], "PASS")
        self.assertEqual(
            restored["evidence_integrity"], "PASS"
        )

        report = restored["evidence_snapshot_report"]

        self.assertTrue(report["complete"])
        self.assertEqual(report["available_count"], 2)

        recovered = {
            item["source_id"]: item["text"]
            for item in report["sources"]
        }

        for source in self.sources:
            self.assertEqual(
                recovered[source["source_id"]],
                source["text"],
            )

        after = reopened.analyze({
            **request,
            "model_id": model_id,
        })

        inline_gate = inline.pop("evidence_execution_gate")
        registered_gate = after.pop("evidence_execution_gate")

        self.assertEqual(
            inline_gate["status"], "NOT_CHECKED"
        )
        self.assertEqual(
            registered_gate["status"], "PASS"
        )

        self.assertFalse(
            inline_gate["registered_model_used"]
        )
        self.assertTrue(
            registered_gate["registered_model_used"]
        )

        self.assertFalse(
            inline_gate["factual_acceptance_authorized"]
        )
        self.assertFalse(
            registered_gate["factual_acceptance_authorized"]
        )

        self.assertTrue(inline["reasoning_executed"])
        self.assertTrue(after["reasoning_executed"])

        inline.pop("registered_model_used")
        after.pop("registered_model_used")

        self.assertEqual(inline, after)

    def test_missing_snapshot_detected_after_restart(self):

        record = self.register()
        model_id = record["model_id"]

        digest = self.model["evidence_manifest"]["S1"]
        self.service.snapshots.path_for(digest).unlink()

        reopened = PersistentKnowledgeService(
            self.registry_dir,
            evidence_directory=self.evidence_dir,
        )

        result = reopened.retrieve({
            "model_id": model_id,
            "include_evidence": True,
        })

        self.assertEqual(result["model_integrity"], "PASS")
        self.assertEqual(result["evidence_integrity"], "INCOMPLETE")
        self.assertEqual(result["integrity"], "INCOMPLETE")

        report = result["evidence_snapshot_report"]

        self.assertFalse(report["complete"])
        self.assertEqual(report["missing_count"], 1)

    def test_corrupted_snapshot_detected_after_restart(self):

        record = self.register()
        model_id = record["model_id"]

        digest = self.model["evidence_manifest"]["S1"]

        self.service.snapshots.path_for(digest).write_bytes(
            b"Modified evidence."
        )

        reopened = PersistentKnowledgeService(
            self.registry_dir,
            evidence_directory=self.evidence_dir,
        )

        result = reopened.retrieve({
            "model_id": model_id,
        })

        self.assertEqual(result["model_integrity"], "PASS")
        self.assertEqual(result["evidence_integrity"], "FAIL")
        self.assertEqual(result["integrity"], "FAIL")

        self.assertEqual(
            result["evidence_snapshot_report"]["invalid_count"],
            1,
        )

    def test_corrupt_existing_snapshot_prevents_registration(self):

        digest = self.model["evidence_manifest"]["S1"]

        self.service.snapshots.path_for(digest).write_bytes(
            b"Pre-existing corrupted snapshot."
        )

        with self.assertRaisesRegex(
            ValueError, "integrity mismatch"
        ):
            self.register()

        self.assertEqual(
            self.service.catalogue()["models"], []
        )

    def test_source_reference_mismatch_rejected(self):

        modified = [
            dict(source) for source in self.sources
        ]

        modified[0]["reference"] = "Incorrect reference"

        with self.assertRaisesRegex(
            ValueError, "Source reference mismatch"
        ):
            self.register(modified)

        self.assertEqual(
            self.service.catalogue()["models"], []
        )

    def test_registration_integrity_scope(self):

        result = self.register()

        self.assertEqual(
            result["integrity_scope"],
            "MODEL_AND_EVIDENCE",
        )

    def test_legacy_model_remains_compatible(self):

        legacy = json.loads(
            Path("knowledge/us_dst_transfer.json").read_text(
                encoding="utf-8-sig"
            )
        )

        result = self.service.register({
            "model": legacy,
        })

        self.assertEqual(
            result["evidence_integrity"],
            "NOT_APPLICABLE",
        )

        retrieved = self.service.retrieve({
            "model_id": result["model_id"],
        })

        self.assertEqual(retrieved["integrity"], "PASS")
        self.assertEqual(
            retrieved["integrity_scope"], "MODEL_ONLY"
        )


if __name__ == "__main__":
    unittest.main()
