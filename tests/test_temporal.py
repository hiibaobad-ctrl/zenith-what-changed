import unittest
from atgr.temporal import TemporalEngine


class TestTemporalEngine(unittest.TestCase):

    def setUp(self):
        self.engine = TemporalEngine(
            "beijing_evidence.json"
        )

    def test_universe_size(self):
        result = self.engine.reason()

        self.assertEqual(
            result["granule_size"], 98
        )

    def test_unseen_october_date(self):
        result = self.engine.reason(
            application_date="2023-10-15",
            loan_type="provident_fund",
        )

        self.assertEqual(
            result["status"], "RESOLVED"
        )

        self.assertEqual(
            result["classification"],
            "second-home treatment"
        )

    def test_before_change_boundary(self):
        result = self.engine.reason(
            application_date="2023-10-31",
            loan_type="provident_fund",
        )

        self.assertEqual(
            result["classification"],
            "second-home treatment"
        )

    def test_exact_change_boundary(self):
        result = self.engine.reason(
            application_date="2023-11-01",
            loan_type="provident_fund",
        )

        self.assertEqual(
            result["classification"],
            "first-home treatment"
        )

    def test_after_evidence_window(self):
        result = self.engine.reason(
            application_date="2023-12-15",
            loan_type="provident_fund",
        )

        self.assertEqual(
            result["status"], "ABSTAIN"
        )

    def test_unknown_date_question(self):
        result = self.engine.reason(
            loan_type="provident_fund"
        )

        self.assertEqual(
            result["status"], "ASK"
        )

        self.assertEqual(
            result["question_field"],
            "application_date"
        )

    def test_rough_boundary(self):
        result = self.engine.reason(
            loan_type="provident_fund"
        )

        approx = result["approximations"]

        self.assertEqual(approx["lower"], [])

        self.assertEqual(
            len(approx["boundary"]), 2
        )

    def test_missing_evidence_not_certainty(self):
        result = self.engine.reason(
            application_date="2023-11-02"
        )

        approx = result["approximations"]

        self.assertTrue(
            approx["unresolved_evidence"]
        )

        self.assertEqual(approx["lower"], [])

        self.assertEqual(
            len(approx["upper_conservative"]), 2
        )

    def test_evidence_traceability(self):
        result = self.engine.reason(
            application_date="2023-11-01",
            loan_type="provident_fund",
        )

        self.assertTrue(result["evidence"])

        self.assertEqual(
            result["evidence"][0]["rule_id"],
            "R003"
        )

    def test_commercial_unverified(self):
        result = self.engine.reason(
            application_date="2023-10-15",
            loan_type="commercial",
        )

        self.assertEqual(
            result["status"], "ABSTAIN"
        )


if __name__ == "__main__":
    unittest.main()
