import unittest

from atgr.decision_granules import (
    DecisionGranulator,
    entropy,
)


class TestDecisionGranules(unittest.TestCase):

    def setUp(self):

        self.engine = DecisionGranulator()

        self.scenarios = [
            {
                "has_record": True,
                "count": 1,
                "outcome": "A",
            },
            {
                "has_record": True,
                "count": 2,
                "outcome": "B",
            },
            {
                "has_record": True,
                "count": 3,
                "outcome": "B",
            },
        ]

    def test_initial_entropy(self):

        self.assertAlmostEqual(
            entropy(["A", "B", "B"]),
            0.918295834,
            places=6,
        )

    def test_coarse_granule_unsafe(self):

        result = self.engine.inspect(
            self.scenarios
        )

        self.assertFalse(
            result["decision_preserving"]
        )

    def test_boolean_information_loss(self):

        self.assertAlmostEqual(
            self.engine.information_gain(
                self.scenarios,
                "has_record",
            ),
            0.0,
        )

    def test_count_information_gain(self):

        self.assertAlmostEqual(
            self.engine.information_gain(
                self.scenarios,
                "count",
            ),
            0.918295834,
            places=6,
        )

    def test_adaptive_refinement(self):

        result = self.engine.refine(
            self.scenarios,
            ["has_record", "count"],
        )

        self.assertEqual(
            result["refinement_field"],
            "count",
        )

    def test_preserving_granule(self):

        result = self.engine.inspect([
            {"outcome": "A"},
            {"outcome": "A"},
        ])

        self.assertTrue(
            result["decision_preserving"]
        )

    def test_unknown_prevents_certainty(self):

        result = self.engine.inspect([
            {"outcome": "A"},
            {"outcome": "unverified"},
        ])

        self.assertFalse(
            result["decision_preserving"]
        )

    def test_empty_granule(self):

        result = self.engine.inspect([])

        self.assertFalse(
            result["decision_preserving"]
        )

    def test_unresolved_without_refinement(self):

        result = self.engine.refine(
            self.scenarios,
            ["has_record"],
        )

        self.assertEqual(
            result["status"],
            "UNRESOLVED",
        )

    def test_uniform_unknown_not_verified(self):

        result = self.engine.refine([
            {"outcome": "unverified"},
            {"outcome": "unverified"},
        ], [])

        self.assertEqual(
            result["status"],
            "UNRESOLVED",
        )


if __name__ == "__main__":
    unittest.main()
