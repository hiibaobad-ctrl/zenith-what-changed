import json
import unittest

from copy import deepcopy

from atgr.proposal_provider import (
    FixtureProvider,
    ProposalParser,
)

from atgr.knowledge_proposal_service import (
    KnowledgeProposalService,
)


class TestKnowledgeProposalService(unittest.TestCase):

    def setUp(self):

        self.payload = {
            "domain": "synthetic_release",
            "claim_id": "FEATURE_SUPPORT",
            "claim": "The feature is supported.",
            "sources": [
                {
                    "source_id": "S1",
                    "reference": "Synthetic release notes",
                    "text": (
                        "Version 1 supports desktop. "
                        "Version 2 supports all platforms."
                    ),
                }
            ],
        }

        self.proposal = {
            "attributes": {
                "platform": [
                    "desktop",
                    "mobile",
                ],
            },
            "versions": ["1", "2"],
            "assertions": [
                {
                    "assertion_id": "A1",
                    "version": "1",
                    "conditions": {
                        "platform": "desktop",
                    },
                    "outcome": "SUPPORTED",
                    "source_id": "S1",
                    "quote":
                        "Version 1 supports desktop.",
                },
                {
                    "assertion_id": "A2",
                    "version": "2",
                    "conditions": {},
                    "outcome": "SUPPORTED",
                    "source_id": "S1",
                    "quote":
                        "Version 2 supports all platforms.",
                },
            ],
        }

    def run_proposal(self, proposal=None):

        provider = FixtureProvider(
            json.dumps(
                self.proposal
                if proposal is None
                else proposal
            )
        )

        service = KnowledgeProposalService(
            provider
        )

        return service.propose(self.payload)

    def test_valid_proposal(self):

        result = self.run_proposal()

        self.assertEqual(
            result["status"],
            "AI_PROPOSAL_REVIEW_REQUIRED",
        )

    def test_context_expansion(self):

        result = self.run_proposal()

        self.assertEqual(
            result["decision_row_count"],
            4,
        )

    def test_unknown_preserved(self):

        result = self.run_proposal()

        self.assertEqual(
            result["outcome_distribution"]["UNKNOWN"],
            1,
        )

    def test_fabricated_quote_rejected(self):

        proposal = deepcopy(self.proposal)

        proposal["assertions"][0]["quote"] = (
            "An invented source quotation."
        )

        result = self.run_proposal(proposal)

        self.assertEqual(
            result["accepted_assertion_count"],
            1,
        )

    def test_provider_cannot_replace_sources(self):

        proposal = deepcopy(self.proposal)

        proposal["sources"] = [
            {"text": "Fabricated document"}
        ]

        with self.assertRaises(ValueError):

            self.run_proposal(proposal)

    def test_provider_cannot_authorize(self):

        proposal = deepcopy(self.proposal)

        proposal["acceptance_authorized"] = True

        with self.assertRaises(ValueError):

            self.run_proposal(proposal)

    def test_review_required(self):

        result = self.run_proposal()

        self.assertTrue(
            result["human_confirmation_required"]
        )

        self.assertFalse(
            result["automatic_execution"]
        )

        self.assertFalse(
            result["acceptance_authorized"]
        )

    def test_malformed_json(self):

        with self.assertRaises(ValueError):

            ProposalParser.parse("{not json}")

    def test_duplicate_keys(self):

        with self.assertRaises(ValueError):

            ProposalParser.parse(
                '{"a": 1, "a": 2}'
            )

    def test_invalid_constants(self):

        with self.assertRaises(ValueError):

            ProposalParser.parse(
                '{"value": NaN}'
            )

    def test_markdown_json(self):

        self.assertEqual(
            ProposalParser.parse(
                '```json\n{"value": 1}\n```'
            ),
            {"value": 1},
        )

    def test_non_object_response(self):

        with self.assertRaises(ValueError):

            ProposalParser.parse("[1, 2]")

    def test_provider_identification(self):

        result = self.run_proposal()

        self.assertEqual(
            result["provider"],
            "FixtureProvider",
        )

    def test_deterministic_response_hash(self):

        first = self.run_proposal()
        second = self.run_proposal()

        self.assertEqual(
            first["provider_response_sha256"],
            second["provider_response_sha256"],
        )


if __name__ == "__main__":

    unittest.main()
