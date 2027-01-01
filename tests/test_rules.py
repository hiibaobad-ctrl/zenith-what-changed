import unittest

from atgr.rules import (
    Truth,
    Predicate,
    TemporalScope,
    KnowledgeRule,
    conjunction,
    disjunction,
)


class TestRules(unittest.TestCase):

    def test_matching_condition(self):
        p = Predicate("owned", "eq", False)

        self.assertEqual(
            p.evaluate({"owned": False}),
            Truth.TRUE,
        )

    def test_failed_condition(self):
        p = Predicate("owned", "eq", False)

        self.assertEqual(
            p.evaluate({"owned": True}),
            Truth.FALSE,
        )

    def test_missing_condition(self):
        p = Predicate("owned", "eq", False)

        self.assertEqual(
            p.evaluate({}),
            Truth.UNKNOWN,
        )

    def test_invalid_boolean_type(self):
        p = Predicate("owned", "eq", False)

        self.assertEqual(
            p.evaluate({"owned": 0}),
            Truth.UNKNOWN,
        )

    def test_conjunction(self):
        self.assertEqual(
            conjunction([Truth.TRUE, Truth.UNKNOWN]),
            Truth.UNKNOWN,
        )

    def test_failure_dominates_conjunction(self):
        self.assertEqual(
            conjunction([Truth.FALSE, Truth.UNKNOWN]),
            Truth.FALSE,
        )

    def test_alternative_support(self):
        self.assertEqual(
            disjunction([Truth.TRUE, Truth.FALSE]),
            Truth.TRUE,
        )

    def test_unknown_alternative(self):
        self.assertEqual(
            disjunction([Truth.FALSE, Truth.UNKNOWN]),
            Truth.UNKNOWN,
        )

    def test_temporal_boundary(self):
        scope = TemporalScope(
            "2023-11-01",
            "2023-11-02",
        )

        self.assertEqual(
            scope.evaluate("2023-11-01"),
            Truth.TRUE,
        )

        self.assertEqual(
            scope.evaluate("2023-10-31"),
            Truth.FALSE,
        )

    def test_unknown_date(self):
        scope = TemporalScope(
            "2023-11-01",
            "2023-11-02",
        )

        self.assertEqual(
            scope.evaluate(None),
            Truth.UNKNOWN,
        )

    def test_invalid_interval(self):
        with self.assertRaises(ValueError):
            TemporalScope(
                "2023-11-02",
                "2023-11-01",
            )

    def make_rule(self):

        return KnowledgeRule(
            rule_id="TEST001",
            domain="synthetic",
            conditions=[
                Predicate("eligible", "eq", True),
                Predicate("score", "gte", 80),
            ],
            temporal_scope=TemporalScope(
                "2023-01-01",
                "2023-12-31",
            ),
            conclusion="eligible",
            hypothesis="Synthetic test rule",
            evidence=[],
            provenance={"type": "synthetic"},
        )

    def test_generic_rule(self):

        result = self.make_rule().applicability({
            "eligible": True,
            "score": 85,
            "application_date": "2023-06-01",
        })

        self.assertEqual(
            result["applicability"], "TRUE"
        )

        self.assertEqual(
            result["candidate_conclusion"],
            "eligible",
        )

    def test_missing_fact_identification(self):

        result = self.make_rule().applicability({
            "eligible": True,
            "application_date": "2023-06-01",
        })

        self.assertEqual(
            result["missing_facts"],
            ["score"],
        )

        self.assertIsNone(
            result["candidate_conclusion"]
        )

    def test_rule_rejection(self):

        result = self.make_rule().applicability({
            "eligible": True,
            "score": 60,
            "application_date": "2023-06-01",
        })

        self.assertEqual(
            result["applicability"], "FALSE"
        )

        self.assertIsNone(
            result["candidate_conclusion"]
        )

    def test_applicability_not_verification(self):

        result = self.make_rule().applicability({
            "eligible": True,
            "score": 90,
            "application_date": "2023-06-01",
        })

        self.assertEqual(
            result["verification_status"],
            "PENDING",
        )


if __name__ == "__main__":
    unittest.main()
