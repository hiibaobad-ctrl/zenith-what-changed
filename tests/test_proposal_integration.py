import json
import unittest

from atgr.knowledge_proposal_service import (
    KnowledgeProposalService,
)


class FakeQwenProvider:

    model = "qwen3:8b"

    def generate(self, messages):
        return json.dumps(PROPOSAL)


SOURCE = (
    "Version 1 supports batch export on desktop. "
    "Version 1 does not support batch export on mobile. "
    "Version 2 supports batch export on desktop and mobile."
)

PROPOSAL = {
    "attributes": {
        "version": ["Version 1", "Version 2"],
        "platform": ["desktop", "mobile"],
    },
    "versions": ["Version 1", "Version 2"],
    "assertions": [
        {
            "assertion_id": "A1",
            "version": "Version 1",
            "conditions": {"platform": ["desktop"]},
            "outcome": "SUPPORTED",
            "source_id": "S1",
            "quote": "Version 1 supports batch export on desktop.",
        },
        {
            "assertion_id": "A2",
            "version": "Version 1",
            "conditions": {"platform": ["mobile"]},
            "outcome": "UNSUPPORTED",
            "source_id": "S1",
            "quote": "Version 1 does not support batch export on mobile.",
        },
        {
            "assertion_id": "A3",
            "version": "Version 2",
            "conditions": {
                "platform": ["desktop", "mobile"]
            },
            "outcome": "SUPPORTED",
            "source_id": "S1",
            "quote": "Version 2 supports batch export on desktop and mobile.",
        },
    ],
}


class TestProposalIntegration(unittest.TestCase):

    def setUp(self):
        self.service = KnowledgeProposalService(
            FakeQwenProvider()
        )

        self.payload = {
            "domain": "batch_export",
            "claim_id": "BATCH_EXPORT_SUPPORT",
            "claim": "Batch export availability by version and platform",
            "sources": [{
                "source_id": "S1",
                "reference": "synthetic://batch-export-spec",
                "text": SOURCE,
            }],
        }

    def test_live_service_normalizes_and_compiles(self):

        result = self.service.propose(self.payload)

        self.assertEqual(
            result["status"],
            "AI_PROPOSAL_REVIEW_REQUIRED",
        )

        self.assertEqual(
            result["model"]["attributes"],
            {"platform": ["desktop", "mobile"]},
        )

        self.assertEqual(
            result["accepted_assertion_count"], 4
        )

        self.assertEqual(
            result["decision_row_count"], 4
        )

        self.assertEqual(
            result["assertion_coverage"], 1.0
        )

        self.assertEqual(
            len(result["proposed_assertions"]), 3
        )

        self.assertEqual(
            len(result["normalized_proposal"]["assertions"]),
            4,
        )

        self.assertTrue(
            result["human_confirmation_required"]
        )

        self.assertFalse(result["acceptance_authorized"])
        self.assertFalse(result["automatic_execution"])

        self.assertEqual(
            result["semantic_verification"],
            "NOT_ESTABLISHED",
        )

    def test_raw_and_normalized_hashes_exist(self):

        result = self.service.propose(self.payload)

        self.assertEqual(
            len(result["provider_response_sha256"]), 64
        )

        self.assertEqual(
            len(result["normalized_proposal_sha256"]), 64
        )

    def test_all_generated_rows_retain_evidence(self):

        result = self.service.propose(self.payload)

        for binding in result["model"]["row_evidence_bindings"]:
            self.assertTrue(binding["assertion_ids"])
            self.assertEqual(
                binding["semantic_verification"],
                "NOT_ESTABLISHED",
            )


if __name__ == "__main__":
    unittest.main()
