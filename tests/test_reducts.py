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


if __name__ == "__main__":
    unittest.main()
