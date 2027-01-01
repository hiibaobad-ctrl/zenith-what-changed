import unittest
from copy import deepcopy

from atgr.evidence_knowledge_compiler import (
    EvidenceKnowledgeCompiler,
)

from atgr.universal_knowledge_service import (
    UniversalKnowledgeService,
)


class TestEvidenceKnowledgeCompiler(unittest.TestCase):

    def setUp(self):

        self.compiler = EvidenceKnowledgeCompiler()
        self.service = UniversalKnowledgeService()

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
                    "reference": "Synthetic document",
                    "text": (
                        "Desktop supports the feature. "
                        "Mobile does not support the feature."
                    ),
                },
            ],
            "assertions": [
                {
                    "assertion_id": "A1",
                    "version": "v1",
                    "conditions": {
                        "platform": "desktop",
                    },
                    "outcome": "SUPPORTED",
                    "source_id": "S1",
                    "quote": "Desktop supports the feature.",
                }
            ],
        }

    def construct(self, payload=None):

        return self.compiler.construct(
            self.payload if payload is None else payload
        )

    def test_context_expansion(self):

        result = self.construct()

        self.assertEqual(
            result["decision_row_count"], 4
        )

    def test_missing_assertions_remain_unknown(self):

        result = self.construct()

        self.assertEqual(
            result["outcome_distribution"]["UNKNOWN"],
            3,
        )

    def test_coverage(self):

        result = self.construct()

        self.assertAlmostEqual(
            result["assertion_coverage"], 0.25
        )

    def test_fabricated_quote_rejected(self):

        payload = deepcopy(self.payload)

        payload["assertions"][0]["quote"] = (
            "This quotation does not exist."
        )

        result = self.construct(payload)

        self.assertEqual(
            result["accepted_assertion_count"], 0
        )

        self.assertEqual(
            result["outcome_distribution"]["UNKNOWN"],
            4,
        )

    def test_unknown_source_rejected(self):

        payload = deepcopy(self.payload)

        payload["assertions"][0]["source_id"] = "MISSING"

        with self.assertRaises(ValueError):

            self.construct(payload)

    def test_conflicting_assertions(self):

        payload = deepcopy(self.payload)

        opposite = deepcopy(
            payload["assertions"][0]
        )

        opposite["assertion_id"] = "A2"
        opposite["outcome"] = "UNSUPPORTED"

        payload["assertions"].append(opposite)

        result = self.construct(payload)

        self.assertEqual(
            result["outcome_distribution"]["CONFLICT"],
            1,
        )

    def test_unknown_context_abstention(self):

        model = self.construct()["model"]

        result = self.service.analyze({
            "model": model,
            "version": "v1",
            "facts": {
                "platform": "mobile",
            },
        })

        self.assertIsNone(result["candidate"])

        self.assertEqual(
            result["status"], "UNRESOLVED"
        )

    def test_partial_context_not_overgeneralized(self):

        model = self.construct()["model"]

        result = self.service.analyze({
            "model": model,
            "version": "v1",
            "facts": {},
        })

        self.assertIsNone(result["candidate"])

    def test_candidate_not_verified(self):

        model = self.construct()["model"]

        result = self.service.analyze({
            "model": model,
            "version": "v1",
            "facts": {
                "platform": "desktop",
            },
        })

        self.assertEqual(
            result["candidate"], "SUPPORTED"
        )

        self.assertFalse(
            result["multi_route_verification"][
                "acceptance_authorized"
            ]
        )

    def test_dna_withheld_for_incomplete_model(self):

        model = self.construct()["model"]

        result = self.service.compare({
            "model": model,
            "before_version": "v1",
            "after_version": "v2",
            "facts": {},
        })

        self.assertIsNone(result["knowledge_dna"])

        self.assertEqual(
            result["model_completeness"],
            "INCOMPLETE",
        )

    def test_invalid_attribute_condition(self):

        payload = deepcopy(self.payload)

        payload["assertions"][0]["conditions"] = {
            "platform": "unknown",
        }

        with self.assertRaises(ValueError):

            self.construct(payload)

    def test_deterministic_model_identity(self):

        first = self.construct()
        second = self.construct()

        self.assertEqual(
            first["model_sha256"],
            second["model_sha256"],
        )

    def test_no_automatic_execution(self):

        result = self.construct()

        self.assertFalse(
            result["automatic_execution"]
        )

        self.assertFalse(
            result["acceptance_authorized"]
        )


if __name__ == "__main__":

    unittest.main()
