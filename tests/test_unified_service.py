import unittest

from copy import deepcopy

from atgr.unified_service import (
    UnifiedReasoningService,
)


class TestUnifiedService(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.service = UnifiedReasoningService()

    def setUp(self):

        self.payload = {
            "domain": "beijing_housing",
            "loan_type": "provident_fund",
            "facts": {
                **self.service.engine.REQUIRED_SCOPE,
                "application_date": "2023-10-31",
                "commercial_record_count": 1,
            },
        }

    def test_health(self):

        self.assertEqual(
            self.service.health()["status"],
            "READY",
        )

    def test_valid_analysis(self):

        result = self.service.analyze(
            self.payload
        )

        self.assertEqual(
            result["candidate"],
            "SECOND_HOME",
        )

    def test_temporal_comparison(self):

        result = self.service.compare(
            self.payload
        )

        self.assertTrue(
            result["outcome_changed"]
        )

        self.assertEqual(
            result["after"]["candidate"],
            "FIRST_HOME",
        )

    def test_unknown_count(self):

        self.payload["facts"][
            "commercial_record_count"
        ] = None

        result = self.service.compare(
            self.payload
        )

        self.assertEqual(
            result["before"]["status"],
            "ASK",
        )

        self.assertEqual(
            result["after"]["candidate"],
            "FIRST_HOME",
        )

    def test_unsupported_domain(self):

        self.payload["domain"] = "unknown"

        result = self.service.analyze(
            self.payload
        )

        self.assertEqual(
            result["status"],
            "UNSUPPORTED_DOMAIN",
        )

        self.assertIsNone(
            result["candidate"]
        )

    def test_unsupported_loan_type(self):

        self.payload["loan_type"] = "commercial"

        result = self.service.analyze(
            self.payload
        )

        self.assertEqual(
            result["status"],
            "UNSUPPORTED_LOAN_TYPE",
        )

    def test_legacy_boolean_rule_rejected(self):

        self.payload["facts"][
            "commercial_loan_history"
        ] = True

        with self.assertRaises(ValueError):

            self.service.analyze(
                self.payload
            )

    def test_no_implicit_domain(self):

        del self.payload["domain"]

        result = self.service.analyze(
            self.payload
        )

        self.assertEqual(
            result["status"],
            "UNSUPPORTED_DOMAIN",
        )

    def test_response_mutation_isolated(self):

        result = self.service.analyze(
            self.payload
        )

        result["candidate"] = "INVALID"

        repeated = self.service.analyze(
            self.payload
        )

        self.assertEqual(
            repeated["candidate"],
            "SECOND_HOME",
        )

    def test_input_not_modified(self):

        original = deepcopy(
            self.payload
        )

        self.service.compare(
            self.payload
        )

        self.assertEqual(
            self.payload,
            original,
        )

    def test_review_not_overstated(self):

        result = self.service.analyze(
            self.payload
        )

        self.assertFalse(
            result["verification_gate"]
            ["all_checks_passed"]
        )

    def test_question_elimination_not_overstated(self):

        result = self.service.compare(
            self.payload
        )

        self.assertFalse(
            result[
                "operational_question_elimination"
            ]
        )


if __name__ == "__main__":
    unittest.main()
