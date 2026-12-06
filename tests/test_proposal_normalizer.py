import unittest
from copy import deepcopy

from atgr.proposal_normalizer import ProposalNormalizer


class TestProposalNormalizer(unittest.TestCase):

    def setUp(self):
        self.normalizer = ProposalNormalizer()

        self.proposal = {
            "attributes": {
                "version": ["Version 1", "Version 2"],
                "platform": ["desktop", "mobile"],
            },
            "versions": ["Version 1", "Version 2"],
            "assertions": [
                {
                    "assertion_id": "A1",
                    "version": "Version 1",
                    "conditions": {"platform": ["desktop"]},
                    "outcome": "SUPPORTED",
                    "source_id": "S1",
                    "quote": "Version 1 supports batch export on desktop.",
                },
                {
                    "assertion_id": "A2",
                    "version": "Version 1",
                    "conditions": {"platform": ["mobile"]},
                    "outcome": "UNSUPPORTED",
                    "source_id": "S1",
                    "quote": "Version 1 does not support batch export on mobile.",
                },
                {
                    "assertion_id": "A3",
                    "version": "Version 2",
                    "conditions": {
                        "platform": ["desktop", "mobile"]
                    },
                    "outcome": "SUPPORTED",
                    "source_id": "S1",
                    "quote": "Version 2 supports batch export on desktop and mobile.",
                },
            ],
        }

    def test_actual_qwen_proposal(self):
        result, report = self.normalizer.normalize(
            self.proposal
        )

        self.assertEqual(
            result["attributes"],
            {"platform": ["desktop", "mobile"]}
        )

        self.assertEqual(len(result["assertions"]), 4)
        self.assertEqual(
            report["normalized_assertion_count"], 4
        )

    def test_array_expansion_is_atomic(self):
        result, _ = self.normalizer.normalize(
            self.proposal
        )

        children = [
            a for a in result["assertions"]
            if a["version"] == "Version 2"
        ]

        self.assertEqual(
            {a["conditions"]["platform"] for a in children},
            {"desktop", "mobile"},
        )

    def test_evidence_is_preserved(self):
        result, _ = self.normalizer.normalize(
            self.proposal
        )

        for item in result["assertions"]:
            original = next(
                a for a in self.proposal["assertions"]
                if (
                    a["source_id"] == item["source_id"]
                    and a["version"] == item["version"]
                    and a["quote"] == item["quote"]
                )
            )

            self.assertEqual(
                item["outcome"], original["outcome"]
            )
            self.assertEqual(
                item["source_id"], original["source_id"]
            )
            self.assertEqual(item["quote"], original["quote"])

    def test_original_is_not_mutated(self):
        original = deepcopy(self.proposal)

        self.normalizer.normalize(self.proposal)

        self.assertEqual(self.proposal, original)

    def test_deterministic_output(self):
        first, _ = self.normalizer.normalize(self.proposal)
        second, _ = self.normalizer.normalize(self.proposal)

        self.assertEqual(first, second)

    def test_generated_ids_are_unique(self):
        result, _ = self.normalizer.normalize(
            self.proposal
        )

        ids = [
            a["assertion_id"]
            for a in result["assertions"]
        ]

        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(all(len(i) <= 100 for i in ids))

    def test_singleton_condition(self):
        result, _ = self.normalizer.normalize(
            self.proposal
        )

        self.assertTrue(
            all(
                not isinstance(
                    a["conditions"]["platform"], list
                )
                for a in result["assertions"]
            )
        )

    def test_multiple_arrays_rejected_as_ambiguous(self):

        proposal = {
            "attributes": {
                "platform": ["desktop", "mobile"],
                "edition": ["basic", "premium"],
            },
            "versions": ["v1"],
            "assertions": [{
                "assertion_id": "A1",
                "version": "v1",
                "conditions": {
                    "platform": ["desktop", "mobile"],
                    "edition": ["basic", "premium"],
                },
                "outcome": "SUPPORTED",
                "source_id": "S1",
                "quote": "Exact evidence.",
            }],
        }

        with self.assertRaisesRegex(
            ValueError, "Ambiguous multi-attribute"
        ):
            self.normalizer.normalize(proposal)

    def test_duplicate_assertion_ids_rejected(self):

        proposal = deepcopy(self.proposal)
        proposal["assertions"][1]["assertion_id"] = "A1"

        with self.assertRaisesRegex(
            ValueError, "Duplicate assertion"
        ):
            self.normalizer.normalize(proposal)

    def test_unknown_scalar_condition_rejected(self):

        proposal = deepcopy(self.proposal)
        proposal["assertions"][0]["conditions"]["platform"] = "server"

        with self.assertRaisesRegex(
            ValueError, "Scalar condition outside"
        ):
            self.normalizer.normalize(proposal)

    def test_unknown_condition_attribute_rejected(self):

        proposal = deepcopy(self.proposal)
        proposal["assertions"][0]["conditions"]["region"] = "north"

        with self.assertRaisesRegex(
            ValueError, "unknown attribute"
        ):
            self.normalizer.normalize(proposal)

    def test_expansion_limit_enforced(self):

        proposal = {
            "attributes": {
                "platform": [f"platform_{i}" for i in range(33)]
            },
            "versions": ["v1"],
            "assertions": [{
                "assertion_id": "A1",
                "version": "v1",
                "conditions": {
                    "platform": [f"platform_{i}" for i in range(33)]
                },
                "outcome": "SUPPORTED",
                "source_id": "S1",
                "quote": "Exact evidence.",
            }],
        }

        with self.assertRaisesRegex(
            ValueError, "expansion limit"
        ):
            self.normalizer.normalize(proposal)

    def test_empty_array_rejected(self):
        proposal = deepcopy(self.proposal)
        proposal["assertions"][0]["conditions"]["platform"] = []

        with self.assertRaises(ValueError):
            self.normalizer.normalize(proposal)

    def test_unknown_value_rejected(self):
        proposal = deepcopy(self.proposal)
        proposal["assertions"][0]["conditions"]["platform"] = [
            "server"
        ]

        with self.assertRaises(ValueError):
            self.normalizer.normalize(proposal)

    def test_duplicate_array_values_rejected(self):
        proposal = deepcopy(self.proposal)
        proposal["assertions"][0]["conditions"]["platform"] = [
            "desktop", "desktop"
        ]

        with self.assertRaises(ValueError):
            self.normalizer.normalize(proposal)

    def test_conflicting_temporal_attribute_rejected(self):
        proposal = deepcopy(self.proposal)
        proposal["attributes"]["version"] = ["v1", "v2"]

        with self.assertRaises(ValueError):
            self.normalizer.normalize(proposal)

    def test_redundant_temporal_condition_removed(self):
        proposal = deepcopy(self.proposal)
        proposal["assertions"][0]["conditions"]["version"] = (
            "Version 1"
        )

        result, _ = self.normalizer.normalize(proposal)

        self.assertNotIn(
            "version",
            result["assertions"][0]["conditions"]
        )

    def test_conflicting_temporal_condition_rejected(self):
        proposal = deepcopy(self.proposal)
        proposal["assertions"][0]["conditions"]["version"] = (
            "Version 2"
        )

        with self.assertRaises(ValueError):
            self.normalizer.normalize(proposal)


if __name__ == "__main__":
    unittest.main()
