import json
import tempfile
import unittest

from pathlib import Path
from copy import deepcopy

from atgr.knowledge_registry import KnowledgeRegistry


class TestKnowledgeRegistry(unittest.TestCase):

    def setUp(self):

        self.temp = tempfile.TemporaryDirectory()

        self.registry = KnowledgeRegistry(
            self.temp.name
        )

        self.model = json.loads(
            Path(
                "knowledge/us_dst_transfer.json"
            ).read_text(encoding="utf-8-sig")
        )

    def tearDown(self):

        self.temp.cleanup()

    def test_registration(self):

        result = self.registry.register(self.model)

        self.assertTrue(result["created"])

        self.assertEqual(
            len(result["model_id"]), 64
        )

    def test_round_trip(self):

        result = self.registry.register(self.model)

        recovered = self.registry.load(
            result["model_id"]
        )

        self.assertEqual(recovered, self.model)

    def test_deduplication(self):

        first = self.registry.register(self.model)
        second = self.registry.register(self.model)

        self.assertEqual(
            first["model_id"],
            second["model_id"],
        )

        self.assertFalse(second["created"])

    def test_key_order_independence(self):

        reordered = dict(
            reversed(list(self.model.items()))
        )

        self.assertEqual(
            self.registry.identity(self.model),
            self.registry.identity(reordered),
        )

    def test_changed_content_changes_identity(self):

        modified = deepcopy(self.model)

        modified["claim"] += " Modified."

        self.assertNotEqual(
            self.registry.identity(self.model),
            self.registry.identity(modified),
        )

    def test_tamper_detection(self):

        record = self.registry.register(self.model)

        path = self.registry.path_for(
            record["model_id"]
        )

        modified = deepcopy(self.model)
        modified["claim"] += " Tampered."

        path.write_text(
            json.dumps(modified),
            encoding="utf-8",
        )

        with self.assertRaisesRegex(
            ValueError,
            "integrity mismatch",
        ):

            self.registry.load(
                record["model_id"]
            )

    def test_path_traversal_rejected(self):

        with self.assertRaises(ValueError):

            self.registry.load("../../server")

    def test_unknown_identity(self):

        with self.assertRaises(ValueError):

            self.registry.load("0" * 64)

    def test_invalid_model_rejected(self):

        model = deepcopy(self.model)

        model["versions"]["2006"].pop()

        with self.assertRaises(ValueError):

            self.registry.register(model)

    def test_catalogue(self):

        self.registry.register(self.model)

        records = self.registry.catalogue()

        self.assertEqual(len(records), 1)

        self.assertEqual(
            records[0]["integrity"],
            "PASS",
        )

    def test_no_false_verification(self):

        result = self.registry.register(self.model)

        self.assertFalse(
            result["acceptance_authorized"]
        )

        self.assertEqual(
            result["factual_verification"],
            "NOT_ESTABLISHED",
        )

    def test_persistence(self):

        record = self.registry.register(self.model)

        reopened = KnowledgeRegistry(
            self.temp.name
        )

        self.assertEqual(
            reopened.load(record["model_id"]),
            self.model,
        )


if __name__ == "__main__":

    unittest.main()
