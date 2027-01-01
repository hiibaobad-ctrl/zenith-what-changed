import unittest

from atgr.engine import ATGREngine, entropy


class TestATGR(unittest.TestCase):

    def setUp(self):
        self.engine = ATGREngine(
            "beijing_evidence.json"
        )

    def test_entropy(self):
        self.assertAlmostEqual(
            entropy(["A", "B"]), 1.0
        )

    def test_certainty(self):
        self.assertEqual(
            entropy(["A", "A"]), 0.0
        )

    def test_initial_universe(self):
        result = self.engine.reason({})

        self.assertEqual(
            result["granule_size"], 4
        )

        self.assertEqual(
            result["status"], "ASK"
        )

        self.assertAlmostEqual(
            result["coverage"], 0.75
        )

    def test_adaptive_loan_question(self):
        result = self.engine.reason({
            "application_date": "2023-09-15"
        })

        self.assertEqual(
            result["status"], "ASK"
        )

        self.assertEqual(
            result["question_field"], "loan_type"
        )

        self.assertAlmostEqual(
            result["information_gain"]["loan_type"],
            1.0
        )

    def test_adaptive_date_question(self):
        result = self.engine.reason({
            "loan_type": "provident_fund"
        })

        self.assertEqual(
            result["status"], "ASK"
        )

        self.assertEqual(
            result["question_field"],
            "application_date"
        )

    def test_historical_outcome(self):
        result = self.engine.reason({
            "application_date": "2023-09-15",
            "loan_type": "provident_fund",
        })

        self.assertEqual(
            result["classification"],
            "second-home treatment"
        )

    def test_updated_outcome(self):
        result = self.engine.reason({
            "application_date": "2023-11-02",
            "loan_type": "provident_fund",
        })

        self.assertEqual(
            result["status"], "RESOLVED"
        )

        self.assertEqual(
            result["classification"],
            "first-home treatment"
        )

        self.assertTrue(result["evidence"])

    def test_missing_evidence(self):
        result = self.engine.reason({
            "application_date": "2023-11-02",
            "loan_type": "commercial",
        })

        self.assertEqual(
            result["status"], "ABSTAIN"
        )

    def test_outside_domain(self):
        result = self.engine.reason({
            "application_date": "2026-12-05",
        })

        self.assertEqual(
            result["status"], "ABSTAIN"
        )


if __name__ == "__main__":
    unittest.main()
