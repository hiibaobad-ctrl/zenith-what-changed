import unittest

from atgr.verification_gate import (
    VerificationGate,
)


class TestVerificationGate(unittest.TestCase):

    def setUp(self):

        self.gate = VerificationGate()

        self.complete = {
            name: "PASS"
            for name in
            self.gate.REQUIRED_CHECKS
        }

    def test_all_checks_pass(self):

        result = self.gate.evaluate(
            self.complete
        )

        self.assertTrue(
            result["all_checks_passed"]
        )

    def test_missing_check(self):

        checks = dict(self.complete)

        del checks["source_integrity"]

        result = self.gate.evaluate(checks)

        self.assertEqual(
            result["status"], "INCOMPLETE"
        )

    def test_failure_blocks(self):

        checks = {
            **self.complete,
            "source_integrity": "FAIL",
        }

        self.assertEqual(
            self.gate.evaluate(checks)["status"],
            "BLOCKED",
        )

    def test_unknown_prevents_acceptance(self):

        checks = {
            **self.complete,
            "evidential_completeness": "UNKNOWN",
        }

        self.assertFalse(
            self.gate.evaluate(checks)
            ["all_checks_passed"]
        )

    def test_invalid_status(self):

        with self.assertRaises(ValueError):

            self.gate.evaluate({
                "source_integrity": "MAYBE"
            })

    def test_incomplete_semantic_search(self):

        self.assertEqual(
            self.gate.semantic_gate({
                "status": "CONSISTENT_SUPPORT",
                "search_complete": False,
            }),
            "UNKNOWN",
        )

    def test_context_sensitive_support(self):

        self.assertEqual(
            self.gate.semantic_gate({
                "status":
                    "CONTEXT_SENSITIVE_SUPPORT",
                "search_complete": True,
            }),
            "UNKNOWN",
        )

    def test_semantic_disagreement(self):

        self.assertEqual(
            self.gate.semantic_gate({
                "status": "SEMANTIC_DISAGREEMENT",
            }),
            "FAIL",
        )

    def test_complete_consistent_support(self):

        self.assertEqual(
            self.gate.semantic_gate({
                "status": "CONSISTENT_SUPPORT",
                "search_complete": True,
            }),
            "PASS",
        )

    def test_pending_review_blocks_elimination(self):

        result = (
            self.gate.question_elimination_gate(
                {
                    "safe_for_question_elimination":
                        True
                },
                "PENDING",
                True,
            )
        )

        self.assertFalse(
            result["operationally_allowed"]
        )

    def test_unknown_scope_blocks_elimination(self):

        result = (
            self.gate.question_elimination_gate(
                {
                    "safe_for_question_elimination":
                        True
                },
                "REVIEWED",
                None,
            )
        )

        self.assertFalse(
            result["operationally_allowed"]
        )

    def test_reviewed_declaration_cannot_authorize(self):

        result = self.gate.question_elimination_gate(
            {"safe_for_question_elimination": True},
            "REVIEWED",
            True,
        )

        self.assertFalse(result["operationally_allowed"])
        self.assertFalse(result["source_review_passed"])
        self.assertFalse(result["scope_confirmed"])

    def test_complete_mathematics_is_not_authorization(self):

        result = self.gate.question_elimination_gate(
            {
                "mathematical_comparison_complete": True,
                "mathematical_preservation_assessed": True,
                "lost_reduct_relevance": ["platform"],
            },
            "REVIEWED",
            True,
        )

        self.assertTrue(result["mathematical_preservation"])
        self.assertEqual(
            result["model_removed_attributes"],
            ["platform"],
        )
        self.assertFalse(result["operationally_allowed"])
        self.assertFalse(
            result["factual_acceptance_authorized"]
        )

    def test_fabricated_review_metadata_rejected(self):

        result = self.gate.question_elimination_gate(
            {
                "mathematical_comparison_complete": True,
                "mathematical_preservation_assessed": True,
                "lost_reduct_relevance": ["platform"],
            },
            {
                "status": "REVIEWED",
                "authenticated": True,
                "reviewer": "fabricated_reviewer",
            },
            True,
        )

        self.assertFalse(
            result["independent_review_authenticated"]
        )
        self.assertFalse(result["operationally_allowed"])

    def test_truthy_mathematical_flags_not_accepted(self):

        result = self.gate.question_elimination_gate(
            {
                "mathematical_comparison_complete": "yes",
                "mathematical_preservation_assessed": 1,
            },
            "REVIEWED",
            True,
        )

        self.assertFalse(result["mathematical_preservation"])
        self.assertFalse(result["operationally_allowed"])

    def test_no_removed_attributes_reported(self):

        result = self.gate.question_elimination_gate(
            {
                "mathematical_comparison_complete": True,
                "mathematical_preservation_assessed": True,
                "lost_reduct_relevance": [],
            },
            "PENDING",
            None,
        )

        self.assertIn(
            "IDENTIFIED_REDUNDANT_ATTRIBUTES",
            result["unresolved_obligations"],
        )
        self.assertFalse(result["operationally_allowed"])


if __name__ == "__main__":
    unittest.main()
