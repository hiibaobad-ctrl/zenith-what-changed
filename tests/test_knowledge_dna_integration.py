import json
import tempfile
import unittest

from pathlib import Path

from atgr.persistent_knowledge_service import PersistentKnowledgeService


class TestKnowledgeDNAIntegration(unittest.TestCase):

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

        self.payload = {
            "model_id": self.record["model_id"],
            "before_version": "2006",
            "after_version": "2007",
            "facts": {
                "calendar_date": "03-20",
            },
        }

    def tearDown(self):

        self.temp.cleanup()

    def test_dna_available(self):

        result = self.service.compare(
            self.payload
        )

        self.assertEqual(
            result["knowledge_dna"]["contextual"][
                "status"
            ],
            "MEASURED",
        )

    def test_expected_entropy(self):

        result = self.service.compare(
            self.payload
        )

        self.assertAlmostEqual(
            result["knowledge_dna"]["contextual"][
                "entropy_change"
            ],
            1.0,
        )

    def test_relevance_consistency(self):

        result = self.service.compare(
            self.payload
        )

        self.assertIn(
            "location",
            result["model_emerged_questions"],
        )

        self.assertEqual(
            result["knowledge_dna"]["contextual"][
                "attribute_changes"
            ]["location"][
                "marginal_relevance_transition"
            ],
            "EMERGED",
        )

    def test_inline_registered_equivalence(self):

        registered = self.service.compare(
            self.payload
        )

        inline_payload = dict(self.payload)
        inline_payload.pop("model_id")
        inline_payload["model"] = self.model

        inline = self.service.compare(
            inline_payload
        )

        self.assertEqual(
            registered["knowledge_dna"],
            inline["knowledge_dna"],
        )

    def test_blocked_context(self):

        payload = {
            **self.payload,
            "facts": {
                "location": "unknown_location",
            },
        }

        result = self.service.compare(payload)

        self.assertEqual(
            result["status"],
            "COMPARISON_BLOCKED",
        )

        self.assertIsNone(
            result["knowledge_dna"]
        )

    def test_no_false_verification(self):

        result = self.service.compare(
            self.payload
        )

        self.assertFalse(
            result["acceptance_authorized"]
        )

        self.assertFalse(
            result["knowledge_dna"][
                "acceptance_authorized"
            ]
        )

        self.assertEqual(
            result["knowledge_dna"][
                "evidence_evolution"
            ],
            "NOT_ESTABLISHED",
        )


if __name__ == "__main__":

    unittest.main()
