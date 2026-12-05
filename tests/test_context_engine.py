import unittest

from copy import deepcopy
from itertools import product

from atgr.context_engine import ContextDecisionEngine


class TestContextEngine(unittest.TestCase):

    def setUp(self):

        self.attributes = {
            "a": [0, 1],
            "b": [0, 1],
        }

        old = []
        new = []

        for a, b in product([0, 1], repeat=2):

            old.append({
                "a": a,
                "b": b,
                "outcome": "YES" if a and b else "NO",
            })

            new.append({
                "a": a,
                "b": b,
                "outcome": "YES" if b else "NO",
            })

        self.versions = {
            "old": old,
            "new": new,
        }

        self.engine = ContextDecisionEngine(
            self.attributes,
            self.versions,
        )

    def test_known_context(self):

        result = self.engine.analyze(
            "old", {"a": 1, "b": 1}
        )

        self.assertEqual(result["candidate"], "YES")

    def test_empty_context_asks(self):

        result = self.engine.analyze("old", {})

        self.assertEqual(result["status"], "ASK")

    def test_conditional_question(self):

        result = self.engine.analyze(
            "old", {"b": 1}
        )

        self.assertEqual(
            result["missing_fields"], ["a"]
        )

    def test_version_dependent_elimination(self):

        result = self.engine.analyze(
            "new", {"b": 1}
        )

        self.assertEqual(result["candidate"], "YES")

    def test_early_resolution(self):

        result = self.engine.analyze(
            "old", {"b": 0}
        )

        self.assertEqual(result["candidate"], "NO")

    def test_wrong_type(self):

        result = self.engine.analyze(
            "old", {"a": True}
        )

        self.assertEqual(
            result["status"], "INVALID_CONTEXT"
        )

    def test_invalid_category(self):

        result = self.engine.analyze(
            "old", {"a": 3}
        )

        self.assertEqual(
            result["status"], "INVALID_CONTEXT"
        )

    def test_unknown_attribute(self):

        result = self.engine.analyze(
            "old", {"unknown": 1}
        )

        self.assertEqual(
            result["status"], "INVALID_CONTEXT"
        )

    def test_unsupported_version(self):

        result = self.engine.analyze("future", {})

        self.assertEqual(
            result["status"], "UNSUPPORTED_VERSION"
        )

    def test_incomplete_universe(self):

        versions = deepcopy(self.versions)

        versions["old"].pop()

        with self.assertRaises(ValueError):

            ContextDecisionEngine(
                self.attributes, versions
            )

    def test_duplicate_context(self):

        versions = deepcopy(self.versions)

        versions["old"].append(
            versions["old"][0]
        )

        with self.assertRaises(ValueError):

            ContextDecisionEngine(
                self.attributes, versions
            )

    def test_reduct_transition(self):

        result = self.engine.compare_versions(
            "old", "new"
        )

        self.assertEqual(
            result["lost_core_attributes"], ["a"]
        )

    def test_unknown_outcome_not_certainty(self):

        versions = deepcopy(self.versions)

        versions["old"][0]["outcome"] = "UNKNOWN"

        engine = ContextDecisionEngine(
            self.attributes, versions
        )

        result = engine.analyze(
            "old", {"a": 0, "b": 0}
        )

        self.assertIsNone(result["candidate"])

        self.assertEqual(result["status"], "UNRESOLVED")

    def test_response_isolation(self):

        result = self.engine.analyze(
            "old", {"a": 1, "b": 1}
        )

        result["compatible_contexts"][0]["outcome"] = "NO"

        repeated = self.engine.analyze(
            "old", {"a": 1, "b": 1}
        )

        self.assertEqual(repeated["candidate"], "YES")


if __name__ == "__main__":
    unittest.main()
