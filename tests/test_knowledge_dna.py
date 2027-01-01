import unittest
import json

from pathlib import Path
from copy import deepcopy

from atgr.knowledge_dna import KnowledgeDNA


class TestKnowledgeDNA(unittest.TestCase):

    def load(self, filename):

        return json.loads(
            Path(filename).read_text(
                encoding="utf-8-sig"
            )
        )

    def python_model(self):

        return self.load(
            "knowledge/python_asyncio.json"
        )

    def dst_model(self):

        return self.load(
            "knowledge/us_dst_transfer.json"
        )

    def test_binary_entropy(self):

        self.assertAlmostEqual(
            KnowledgeDNA.entropy([0, 1]),
            1.0,
        )

    def test_uniform_outcome(self):

        self.assertAlmostEqual(
            KnowledgeDNA.entropy([1, 1]),
            0.0,
        )

    def test_empty_entropy(self):

        self.assertIsNone(
            KnowledgeDNA.entropy([])
        )

    def test_mutual_information(self):

        self.assertAlmostEqual(
            KnowledgeDNA.mutual_information(
                [0, 1], [0, 1]
            ),
            1.0,
        )

    def test_python_relevance_disappearance(self):

        result = KnowledgeDNA.compare(
            self.python_model(),
            "3.7",
            "3.11",
            {"event_loop": "default"},
        )["contextual"]

        self.assertAlmostEqual(
            result["entropy_change"], -1.0
        )

        self.assertEqual(
            result["attribute_changes"]["platform"][
                "marginal_relevance_transition"
            ],
            "DISAPPEARED",
        )

    def test_dst_relevance_emergence(self):

        result = KnowledgeDNA.compare(
            self.dst_model(),
            "2006",
            "2007",
            {"calendar_date": "03-20"},
        )["contextual"]

        self.assertAlmostEqual(
            result["entropy_change"], 1.0
        )

        self.assertEqual(
            result["attribute_changes"]["location"][
                "marginal_relevance_transition"
            ],
            "EMERGED",
        )

    def test_decision_drift(self):

        result = KnowledgeDNA.compare(
            self.dst_model(),
            "2006",
            "2007",
            {"calendar_date": "03-20"},
        )["contextual"]

        self.assertAlmostEqual(
            result["decision_drift"], 0.5
        )

    def test_partition_variation(self):

        result = KnowledgeDNA.compare(
            self.dst_model(),
            "2006",
            "2007",
            {"calendar_date": "03-20"},
        )["contextual"]

        self.assertAlmostEqual(
            result["partition_variation"], 1.0
        )

    def test_identity_transition(self):

        result = KnowledgeDNA.compare(
            self.python_model(),
            "3.7",
            "3.7",
        )["global"]

        self.assertAlmostEqual(
            result["decision_drift"], 0.0
        )

        self.assertAlmostEqual(
            result["partition_variation"], 0.0
        )

    def test_label_flip_preserves_partition(self):

        before = [
            {"x": 0, "outcome": "SUPPORTED"},
            {"x": 1, "outcome": "UNSUPPORTED"},
        ]

        after = [
            {"x": 0, "outcome": "UNSUPPORTED"},
            {"x": 1, "outcome": "SUPPORTED"},
        ]

        result = KnowledgeDNA.measure(
            before, after, ["x"]
        )

        self.assertAlmostEqual(
            result["decision_drift"], 1.0
        )

        self.assertAlmostEqual(
            result["partition_variation"], 0.0
        )

    def test_direction_reversal(self):

        model = self.dst_model()

        forward = KnowledgeDNA.compare(
            model, "2006", "2007"
        )["global"]

        backward = KnowledgeDNA.compare(
            model, "2007", "2006"
        )["global"]

        self.assertAlmostEqual(
            forward["entropy_change"],
            -backward["entropy_change"],
        )

        self.assertAlmostEqual(
            forward["partition_variation"],
            backward["partition_variation"],
        )

    def test_no_compatible_context(self):

        result = KnowledgeDNA.compare(
            self.dst_model(),
            "2006",
            "2007",
            {"location": "unknown"},
        )["contextual"]

        self.assertEqual(
            result["status"],
            "NO_COMPATIBLE_CONTEXTS",
        )

        self.assertIsNone(
            result["decision_drift"]
        )

    def test_reject_misaligned_universe(self):

        model = self.dst_model()

        modified = deepcopy(
            model["versions"]["2007"]
        )

        modified.pop()

        with self.assertRaises(ValueError):

            KnowledgeDNA.measure(
                model["versions"]["2006"],
                modified,
                sorted(model["attributes"]),
            )

    def test_no_factual_authorization(self):

        result = KnowledgeDNA.compare(
            self.dst_model(),
            "2006",
            "2007",
        )

        self.assertFalse(
            result["acceptance_authorized"]
        )


if __name__ == "__main__":

    unittest.main()
