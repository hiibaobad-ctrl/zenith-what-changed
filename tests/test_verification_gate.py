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

    def test_reviewed_scoped_elimination(self):

        result = (
            self.gate.question_elimination_gate(
                {
                    "safe_for_question_elimination":
                        True
                },
                "REVIEWED",
                True,
            )
        )

        self.assertTrue(
            result["operationally_allowed"]
        )


if __name__ == "__main__":
    unittest.main()
