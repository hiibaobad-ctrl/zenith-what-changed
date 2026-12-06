import unittest

from atgr.reducts import RoughSetReductEngine


class TestReducts(unittest.TestCase):

    def setUp(self):

        self.engine = RoughSetReductEngine()

        self.old = [
            {"count": 0, "outcome": "A"},
            {"count": 1, "outcome": "B"},
            {"count": 2, "outcome": "C"},
        ]

        self.new = [
            {"count": 0, "outcome": "A"},
            {"count": 1, "outcome": "A"},
            {"count": 2, "outcome": "A"},
        ]

    def test_full_dependency(self):

        self.assertEqual(
            self.engine.dependency(
                self.old, ["count"]
            ),
            1.0,
        )

    def test_empty_old_dependency(self):

        self.assertEqual(
            self.engine.dependency(
                self.old, []
            ),
            0.0,
        )

    def test_old_reduct(self):

        self.assertEqual(
            self.engine.reducts(
                self.old, ["count"]
            )["reducts"],
            [["count"]],
        )

    def test_constant_decision(self):

        self.assertEqual(
            self.engine.reducts(
                self.new, ["count"]
            )["reducts"],
            [[]],
        )

    def test_temporal_attribute_removal(self):

        result = self.engine.compare(
            self.old,
            self.new,
            ["count"],
        )

        self.assertEqual(
            result["lost_core_attributes"],
            ["count"],
        )

    def test_alternative_reducts(self):

        rows = [
            {"a": 0, "b": 0, "outcome": "X"},
            {"a": 1, "b": 1, "outcome": "Y"},
        ]

        result = self.engine.reducts(
            rows, ["a", "b"]
        )

        self.assertEqual(
            result["reducts"],
            [["a"], ["b"]],
        )

        self.assertEqual(
            result["core"],
            [],
        )

    def test_unknown_prevents_complete_decision(self):

        rows = [
            {"a": 0, "outcome": "UNKNOWN"},
            {"a": 1, "outcome": "X"},
        ]

        result = self.engine.reducts(
            rows, ["a"]
        )

        self.assertFalse(
            result["decision_complete"]
        )

    def test_inconsistent_table(self):

        rows = [
            {"a": 0, "outcome": "X"},
            {"a": 0, "outcome": "Y"},
        ]

        result = self.engine.reducts(
            rows, ["a"]
        )

        self.assertEqual(
            result["dependency_degree"],
            0.0,
        )

        self.assertFalse(
            result["decision_complete"]
        )

    def test_different_universe_rejected(self):

        with self.assertRaises(ValueError):

            self.engine.compare(
                self.old,
                self.new[:-1],
                ["count"],
            )

    def test_empty_table_rejected(self):

        with self.assertRaises(ValueError):

            self.engine.reducts(
                [], ["count"]
            )


    def test_empty_positive_region_is_not_informative(self):

        rows = [
            {"a": 0, "outcome": "UNKNOWN"},
            {"a": 1, "outcome": "UNKNOWN"},
        ]

        result = self.engine.reducts(rows, ["a"])

        self.assertEqual(result["reducts"], [[]])
        self.assertFalse(result["positive_region_nonempty"])
        self.assertFalse(result["reducts_informative"])
        self.assertFalse(result["decision_complete"])
        self.assertFalse(result["operational_authorization"])

    def test_unknown_markers_are_case_insensitive(self):

        rows = [
            {"a": 0, "outcome": "UnVerified"},
            {"a": 1, "outcome": "conflicting evidence"},
        ]

        result = self.engine.reducts(rows, ["a"])

        self.assertEqual(result["unknown_decisions"], 2)
        self.assertFalse(result["decision_complete"])

    def test_non_hashable_values_rejected(self):

        rows = [
            {"a": [1, 2], "outcome": "A"},
        ]

        with self.assertRaises(ValueError):
            self.engine.reducts(rows, ["a"])

    def test_missing_attribute_rejected(self):

        rows = [
            {"outcome": "A"},
        ]

        with self.assertRaises(ValueError):
            self.engine.reducts(rows, ["a"])

    def test_question_elimination_never_authorized_by_reducts(self):

        result = self.engine.compare(
            self.old,
            self.new,
            ["count"],
        )

        self.assertTrue(
            result["mathematical_comparison_complete"]
        )

        self.assertFalse(
            result["safe_for_question_elimination"]
        )

        self.assertFalse(
            result["operational_authorization"]
        )

    def test_inconsistent_rows_are_reported(self):

        rows = [
            {"a": 0, "outcome": "A"},
            {"a": 0, "outcome": "B"},
            {"a": 1, "outcome": "C"},
        ]

        result = self.engine.reducts(rows, ["a"])

        self.assertEqual(result["inconsistent_rows"], 2)
        self.assertEqual(result["positive_region_size"], 1)
        self.assertFalse(result["decision_complete"])

    def test_duplicate_context_rejected(self):

        rows = [
            {"a": 0, "outcome": "A"},
            {"a": 0, "outcome": "A"},
        ]

        with self.assertRaises(ValueError):
            self.engine.compare(rows, rows, ["a"])



if __name__ == "__main__":
    unittest.main()
