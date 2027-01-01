import unittest
from copy import deepcopy

from atgr.historical_reasoner import HistoricalReasoner
from atgr.structural_binding import StructuralPolicyBinder


class TestHistoricalReasoner(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.bindings = StructuralPolicyBinder().build()

    def setUp(self):

        self.engine = HistoricalReasoner(
            deepcopy(self.bindings)
        )

        self.facts = {
            **self.engine.REQUIRED_SCOPE,
            "application_date": "2023-10-31",
            "commercial_record_count": 1,
        }

    def analyze(self, **changes):

        return self.engine.analyze({
            **self.facts,
            **changes,
        })

    def test_old_first_home(self):

        self.assertEqual(
            self.analyze(
                commercial_record_count=0
            )["candidate"],
            "FIRST_HOME",
        )

    def test_old_second_home(self):

        self.assertEqual(
            self.analyze()["candidate"],
            "SECOND_HOME",
        )

    def test_old_multiple_records(self):

        self.assertEqual(
            self.analyze(
                commercial_record_count=2
            )["candidate"],
            "NOT_GRANTED",
        )

    def test_large_count(self):

        self.assertEqual(
            self.analyze(
                commercial_record_count=100
            )["candidate"],
            "NOT_GRANTED",
        )

    def test_old_missing_count(self):

        result = self.analyze(
            commercial_record_count=None
        )

        self.assertEqual(
            result["status"], "ASK"
        )

        self.assertIn(
            "commercial_record_count",
            result["missing_fields"],
        )

    def test_updated_missing_count(self):

        result = self.analyze(
            application_date="2023-11-01",
            commercial_record_count=None,
        )

        self.assertEqual(
            result["candidate"],
            "FIRST_HOME",
        )

    def test_negative_count(self):

        self.assertEqual(
            self.analyze(
                commercial_record_count=-1
            )["status"],
            "INVALID_CONTEXT",
        )

    def test_boolean_count(self):

        self.assertEqual(
            self.analyze(
                commercial_record_count=True
            )["status"],
            "INVALID_CONTEXT",
        )

    def test_fractional_count(self):

        self.assertEqual(
            self.analyze(
                commercial_record_count=1.5
            )["status"],
            "INVALID_CONTEXT",
        )

    def test_string_count(self):

        self.assertEqual(
            self.analyze(
                commercial_record_count="1"
            )["status"],
            "INVALID_CONTEXT",
        )

    def test_missing_scope(self):

        result = self.analyze(
            beijing_home_count=None
        )

        self.assertEqual(
            result["status"], "ASK"
        )

    def test_incompatible_property_count(self):

        self.assertEqual(
            self.analyze(
                beijing_home_count=1
            )["status"],
            "OUTSIDE_MODELED_SCOPE",
        )

    def test_invalid_scope_type(self):

        self.assertEqual(
            self.analyze(
                beijing_home_count=False
            )["status"],
            "OUTSIDE_MODELED_SCOPE",
        )

    def test_transitional_exception(self):

        self.assertEqual(
            self.analyze(
                transitional_exception=True
            )["status"],
            "OUTSIDE_MODELED_SCOPE",
        )

    def test_administrative_scope(self):

        self.assertEqual(
            self.analyze(
                administrative_scope="other"
            )["status"],
            "OUTSIDE_MODELED_SCOPE",
        )

    def test_missing_date(self):

        self.assertEqual(
            self.analyze(
                application_date=None
            )["status"],
            "ASK",
        )

    def test_unsupported_date(self):

        self.assertEqual(
            self.analyze(
                application_date="2026-12-05"
            )["status"],
            "OUTSIDE_MODELED_DATES",
        )

    def test_missing_binding_category(self):

        modified = deepcopy(self.bindings)

        modified["old_bindings"].pop()

        with self.assertRaises(ValueError):

            HistoricalReasoner(modified)

    def test_review_remains_pending(self):

        result = self.analyze()

        self.assertEqual(
            result["verification_gate"]["status"],
            "INCOMPLETE",
        )

        self.assertFalse(
            result["verification_gate"]
            ["all_checks_passed"]
        )

    def test_operational_elimination_blocked(self):

        result = self.analyze()

        self.assertFalse(
            result["question_elimination"]
            ["operationally_allowed"]
        )

    def test_unmatched_evidence_blocks_candidate(self):

        modified = deepcopy(self.bindings)

        modified["status"] = "UNVERIFIED"

        with self.assertRaises(ValueError):

            HistoricalReasoner(modified)


if __name__ == "__main__":
    unittest.main()
