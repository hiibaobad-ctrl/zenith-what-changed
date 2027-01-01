import sys
import unittest

from pathlib import Path
from unittest.mock import patch

sys.path.insert(
    0,
    str(Path(__file__).resolve().parent)
)

import test_evidence_persistence_lifecycle as lifecycle

from atgr.persistent_knowledge_service import (
    PersistentKnowledgeService,
)


class TestEvidenceExecutionGate(unittest.TestCase):

    def setUp(self):
        self.fixture = lifecycle.TestEvidencePersistenceLifecycle(
            "test_complete_registration"
        )
        self.addCleanup(self.fixture.doCleanups)
        self.fixture.setUp()

        self.model = self.fixture.model
        self.sources = self.fixture.sources
        self.service = self.fixture.service

        registration = self.fixture.register()

        self.model_id = registration["model_id"]

        self.analysis_request = {
            "model_id": self.model_id,
            "version": "v1",
            "facts": {"platform": "desktop"},
        }

        self.comparison_request = {
            "model_id": self.model_id,
            "before_version": "v1",
            "after_version": "v2",
            "facts": {"platform": "desktop"},
        }

        self.digest = self.model["evidence_manifest"]["S1"]

        self.snapshot = self.service.snapshots.path_for(
            self.digest
        )

    def reopen(self):
        return PersistentKnowledgeService(
            self.fixture.registry_dir,
            evidence_directory=self.fixture.evidence_dir,
        )

    def assert_blocked(self, expected_status):

        service = self.reopen()

        with patch.object(
            service.engine,
            "analyze",
            side_effect=AssertionError(
                "Blocked analysis must not execute"
            ),
        ) as engine:

            result = service.analyze(
                self.analysis_request
            )

            engine.assert_not_called()

        self.assertEqual(
            result["status"],
            "EVIDENCE_EXECUTION_BLOCKED",
        )

        self.assertIsNone(result["candidate"])
        self.assertFalse(result["reasoning_executed"])

        gate = result["evidence_execution_gate"]

        self.assertEqual(gate["status"], expected_status)
        self.assertEqual(gate["snapshot_coverage"], 0.5)
        self.assertFalse(gate["reasoning_execution_allowed"])
        self.assertFalse(gate["candidate_release_authorized"])
        self.assertFalse(gate["factual_acceptance_authorized"])

        self.assertEqual(result["model_id"], self.model_id)

        with patch.object(
            service.engine,
            "compare",
            side_effect=AssertionError(
                "Blocked comparison must not execute"
            ),
        ) as engine:

            comparison = service.compare(
                self.comparison_request
            )

            engine.assert_not_called()

        self.assertEqual(
            comparison["status"],
            "EVIDENCE_EXECUTION_BLOCKED",
        )

        self.assertIsNone(comparison["before"])
        self.assertIsNone(comparison["after"])
        self.assertIsNone(comparison["knowledge_dna"])

        self.assertFalse(
            comparison["operational_question_elimination"]
        )

        self.assertFalse(
            comparison["acceptance_authorized"]
        )

    def test_complete_evidence_allows_analysis(self):

        result = self.reopen().analyze(
            self.analysis_request
        )

        self.assertTrue(result["reasoning_executed"])

        self.assertEqual(
            result["candidate"],
            "SUPPORTED",
        )

        self.assertEqual(
            result["evidence_execution_gate"]["status"],
            "PASS",
        )

        self.assertFalse(
            result["independent_acceptance_authorized"]
        )

    def test_complete_evidence_allows_comparison(self):

        result = self.reopen().compare(
            self.comparison_request
        )

        self.assertTrue(result["reasoning_executed"])

        self.assertEqual(
            result["evidence_execution_gate"]["status"],
            "PASS",
        )

        self.assertFalse(result["acceptance_authorized"])

    def test_missing_snapshot_blocks_both_operations(self):

        self.snapshot.unlink()

        self.assert_blocked("INCOMPLETE")

    def test_corrupted_snapshot_blocks_both_operations(self):

        self.snapshot.write_bytes(b"Modified evidence.")

        self.assert_blocked("FAIL")

    def test_restoration_recovers_original_analysis(self):

        baseline = self.reopen().analyze(
            self.analysis_request
        )

        self.snapshot.write_bytes(b"Modified evidence.")

        self.assert_blocked("FAIL")

        self.snapshot.unlink()

        self.service.snapshots.put(
            self.sources[0]["text"],
            expected_digest=self.digest,
        )

        recovered = self.reopen().analyze(
            self.analysis_request
        )

        self.assertEqual(baseline, recovered)

    def test_restoration_recovers_original_comparison(self):

        baseline = self.reopen().compare(
            self.comparison_request
        )

        self.snapshot.unlink()

        self.assert_blocked("INCOMPLETE")

        self.service.snapshots.put(
            self.sources[0]["text"],
            expected_digest=self.digest,
        )

        recovered = self.reopen().compare(
            self.comparison_request
        )

        self.assertEqual(baseline, recovered)

    def test_inline_model_preview_explicitly_unverified(self):

        result = self.service.analyze({
            "model": self.model,
            "version": "v1",
            "facts": {"platform": "desktop"},
        })

        gate = result["evidence_execution_gate"]

        self.assertEqual(gate["status"], "NOT_CHECKED")

        self.assertEqual(
            gate["execution_mode"],
            "INLINE_MODEL_PREVIEW",
        )

        self.assertFalse(
            gate["factual_acceptance_authorized"]
        )

    def test_legacy_model_remains_usable(self):

        import json

        model = json.loads(
            Path("knowledge/us_dst_transfer.json")
            .read_text(encoding="utf-8-sig")
        )

        registration = self.service.register({
            "model": model
        })

        result = self.service.analyze({
            "model_id": registration["model_id"],
            "version": "2007",
            "facts": {
                "calendar_date": "03-20",
                "location": "new_york",
            },
        })

        gate = result["evidence_execution_gate"]

        self.assertEqual(
            gate["status"],
            "NOT_APPLICABLE",
        )

        self.assertEqual(
            gate["execution_mode"],
            "MODEL_ONLY",
        )

        self.assertTrue(result["reasoning_executed"])
        self.assertEqual(result["candidate"], "SUPPORTED")


if __name__ == "__main__":
    unittest.main()
