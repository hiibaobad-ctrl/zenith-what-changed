import json
import tempfile
import unittest

from copy import deepcopy
from pathlib import Path

from atgr.persistent_knowledge_service import PersistentKnowledgeService


class TestPersistentKnowledgeService(unittest.TestCase):

    def setUp(self):

        self.temp = tempfile.TemporaryDirectory()

        self.service = PersistentKnowledgeService(
            self.temp.name
        )

        self.model = json.loads(
            Path("knowledge/us_dst_transfer.json")
            .read_text(encoding="utf-8-sig")
        )

        self.record = self.service.register({
            "model": self.model,
        })

        self.model_id = self.record["model_id"]

    def tearDown(self):

        self.temp.cleanup()

    def test_catalogue(self):

        result = self.service.catalogue()

        self.assertEqual(
            len(result["models"]), 1
        )

    def test_retrieve(self):

        result = self.service.retrieve({
            "model_id": self.model_id,
        })

        self.assertEqual(
            result["model"], self.model
        )

    def test_analyze_registered(self):

        result = self.service.analyze({
            "model_id": self.model_id,
            "version": "2007",
            "facts": {
                "calendar_date": "03-20",
            },
        })

        self.assertEqual(result["status"], "ASK")

        self.assertEqual(
            result["missing_fields"],
            ["location"],
        )

        self.assertTrue(
            result["registered_model_used"]
        )

    def test_inline_registered_equivalence(self):

        request = {
            "version": "2007",
            "facts": {
                "calendar_date": "03-20",
            },
        }

        inline = self.service.analyze({
            **request,
            "model": self.model,
        })

        registered = self.service.analyze({
            **request,
            "model_id": self.model_id,
        })

        inline_gate = inline.pop("evidence_execution_gate")
        registered_gate = registered.pop("evidence_execution_gate")

        self.assertEqual(
            inline_gate["status"], "NOT_APPLICABLE"
        )
        self.assertEqual(
            registered_gate["status"], "NOT_APPLICABLE"
        )

        self.assertFalse(
            inline_gate["registered_model_used"]
        )
        self.assertTrue(
            registered_gate["registered_model_used"]
        )

        self.assertFalse(
            inline_gate["factual_acceptance_authorized"]
        )
        self.assertFalse(
            registered_gate["factual_acceptance_authorized"]
        )

        self.assertTrue(inline["reasoning_executed"])
        self.assertTrue(registered["reasoning_executed"])

        inline.pop("registered_model_used")
        registered.pop("registered_model_used")

        self.assertEqual(inline, registered)

    def test_comparison(self):

        result = self.service.compare({
            "model_id": self.model_id,
            "before_version": "2006",
            "after_version": "2007",
            "facts": {
                "calendar_date": "03-20",
            },
        })

        self.assertEqual(
            result["model_emerged_questions"],
            ["location"],
        )

        self.assertFalse(
            result["acceptance_authorized"]
        )

    def test_reject_two_model_inputs(self):

        with self.assertRaises(ValueError):

            self.service.analyze({
                "model_id": self.model_id,
                "model": self.model,
            })

    def test_reject_missing_model_input(self):

        with self.assertRaises(ValueError):

            self.service.analyze({})

    def test_unknown_identifier(self):

        with self.assertRaises(ValueError):

            self.service.retrieve({
                "model_id": "0" * 64,
            })

    def test_validation_consistency(self):

        modified = deepcopy(self.model)

        modified["versions"]["2007"][0][
            "outcome"
        ] = "UNREVIEWED_CUSTOM_OUTCOME"

        with self.assertRaises(ValueError):

            self.service.register({
                "model": modified,
            })

        with self.assertRaises(ValueError):

            self.service.engine.validate({
                "model": modified,
            })

    def test_attribute_order_invariance(self):

        reordered = deepcopy(self.model)

        reordered["attributes"] = dict(
            reversed(
                list(
                    reordered["attributes"].items()
                )
            )
        )

        request = {
            "version": "2007",
            "facts": {},
        }

        first = self.service.analyze({
            **request,
            "model": self.model,
        })

        second = self.service.analyze({
            **request,
            "model": reordered,
        })

        self.assertEqual(first, second)

    def test_no_false_authorization(self):

        result = self.service.analyze({
            "model_id": self.model_id,
            "version": "2007",
            "facts": {
                "calendar_date": "03-20",
                "location": "new_york",
            },
        })

        self.assertEqual(
            result["candidate"],
            "SUPPORTED",
        )

        self.assertFalse(
            result["multi_route_verification"][
                "acceptance_authorized"
            ]
        )

    def test_reopened_service(self):

        reopened = PersistentKnowledgeService(
            self.temp.name
        )

        result = reopened.retrieve({
            "model_id": self.model_id,
        })

        self.assertEqual(
            result["model"], self.model
        )


if __name__ == "__main__":

    unittest.main()
