import unittest

from atgr.counterfactual import CounterfactualEngine


class TestCounterfactualEngine(unittest.TestCase):

    def setUp(self):
        self.engine = CounterfactualEngine(
            "beijing_evidence.json"
        )

    def test_semantic_compression(self):
        result = self.engine.temporal_granules(
            "provident_fund"
        )

        self.assertEqual(
            result["original_size"], 49
        )

        self.assertEqual(
            result["granule_count"], 2
        )

        self.assertAlmostEqual(
            result["compression"],
            1 - 2 / 49,
            places=5,
        )

    def test_granule_boundaries(self):
        granules = self.engine.temporal_granules(
            "provident_fund"
        )["granules"]

        self.assertEqual(
            granules[0]["days"], 47
        )

        self.assertEqual(
            granules[1]["days"], 2
        )

        self.assertEqual(
            granules[1]["start"], "2023-11-01"
        )

    def test_policy_transition(self):
        changes = self.engine.transitions(
            "provident_fund"
        )

        self.assertEqual(len(changes), 1)

        self.assertEqual(
            changes[0]["transition_date"],
            "2023-11-01",
        )

        self.assertEqual(
            changes[0]["status"],
            "EVIDENCE_LINKED_CHANGE",
        )

    def test_evidence_boundary(self):
        changes = self.engine.transitions(
            "commercial"
        )

        self.assertEqual(
            changes[0]["status"],
            "EVIDENCE_BOUNDARY",
        )

    def test_minimal_date_counterfactual(self):
        result = self.engine.find_counterfactuals(
            "2023-10-31",
            "provident_fund",
            forward_only=True,
            mutable_fields=("application_date",),
        )

        self.assertEqual(
            result["status"], "FOUND"
        )

        best = result["minimal"]

        self.assertEqual(
            best["day_distance"], 1
        )

        self.assertEqual(
            best["application_date"],
            "2023-11-01",
        )

        self.assertEqual(
            best["changed_fields"], 1
        )

    def test_minimal_loan_counterfactual(self):
        result = self.engine.find_counterfactuals(
            "2023-09-15",
            "provident_fund",
        )

        best = result["minimal"]

        self.assertEqual(
            best["day_distance"], 0
        )

        self.assertEqual(
            best["loan_type"], "commercial"
        )

    def test_unsupported_original(self):
        result = self.engine.find_counterfactuals(
            "2023-10-15",
            "commercial",
        )

        self.assertEqual(
            result["status"], "ABSTAIN"
        )

    def test_forward_only(self):
        result = self.engine.find_counterfactuals(
            "2023-11-02",
            "provident_fund",
            forward_only=True,
        )

        self.assertEqual(
            result["status"],
            "NO_SUPPORTED_COUNTERFACTUAL",
        )

    def test_counterfactual_has_evidence(self):
        result = self.engine.find_counterfactuals(
            "2023-10-31",
            "provident_fund",
        )

        for candidate in result["counterfactuals"]:
            self.assertTrue(
                candidate["evidence"]
            )

            self.assertNotIn(
                candidate["outcome"],
                [
                    "unverified",
                    "conflicting evidence",
                ],
            )

    def test_immutable_context(self):
        result = self.engine.find_counterfactuals(
            "2023-10-31",
            "provident_fund",
            mutable_fields=(),
        )

        self.assertEqual(
            result["status"],
            "NO_SUPPORTED_COUNTERFACTUAL",
        )

    def test_verification_label(self):
        result = self.engine.find_counterfactuals(
            "2023-10-31",
            "provident_fund",
        )

        self.assertEqual(
            result["minimal"]["verification_status"],
            "ENCODED_EVIDENCE_ONLY",
        )


if __name__ == "__main__":
    unittest.main()
