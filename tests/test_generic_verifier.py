import unittest

from atgr.knowledge import KnowledgeBase
from atgr.generic_verifier import GenericVerifier


class MockSource:

    def verify_quote(self, source_id, quote):
        return {
            "status": "QUOTE_MATCHED",
            "source_hash": "synthetic-test-hash",
        }


class MockSemantic:

    def verify(self, premise, hypothesis):
        return {
            "status": "SEMANTIC_SUPPORT",
        }


class RejectSemantic:

    def verify(self, premise, hypothesis):
        return {
            "status": "SEMANTIC_CONTRADICTION",
        }


class TestGenericVerifier(unittest.TestCase):

    def setUp(self):

        self.knowledge = KnowledgeBase(
            "knowledge/beijing_housing.json"
        )

        self.verifier = GenericVerifier(
            self.knowledge,
            MockSource(),
            MockSemantic(),
        )

        self.facts = {
            "application_date": "2023-11-01",
            "loan_type": "provident_fund",
            "beijing_home_owned": False,
            "commercial_loan_history": True,
            "provident_fund_loan_history": False,
            "provident_fund_contributor": True,
        }

    def test_load_rules(self):
        self.assertEqual(
            len(self.knowledge.rules), 3
        )

    def test_generic_verification(self):

        result = self.verifier.analyze(self.facts)

        self.assertEqual(
            result["status"],
            "IMPLEMENTED_CHECKS_PASSED",
        )

    def test_missing_context(self):

        facts = {
            **self.facts,
            "beijing_home_owned": None,
        }

        result = self.verifier.analyze(facts)

        self.assertEqual(result["status"], "ASK")

        self.assertIn(
            "beijing_home_owned",
            result["missing_facts"],
        )

    def test_incompatible_context(self):

        facts = {
            **self.facts,
            "beijing_home_owned": True,
        }

        result = self.verifier.analyze(facts)

        self.assertEqual(
            result["status"], "ABSTAIN"
        )

    def test_historical_rule(self):

        facts = {
            **self.facts,
            "application_date": "2023-10-31",
        }

        result = self.verifier.analyze(facts)

        self.assertEqual(
            result["supported_candidates"],
            ["second-home treatment"],
        )

    def test_commercial_rule(self):

        facts = {
            **self.facts,
            "application_date": "2023-09-15",
            "loan_type": "commercial",
        }

        result = self.verifier.analyze(facts)

        self.assertEqual(
            result["supported_candidates"],
            ["first-home treatment"],
        )

    def test_semantic_rejection(self):

        verifier = GenericVerifier(
            self.knowledge,
            MockSource(),
            RejectSemantic(),
        )

        result = verifier.analyze(self.facts)

        self.assertEqual(
            result["status"], "ABSTAIN"
        )

    def test_outside_temporal_scope(self):

        facts = {
            **self.facts,
            "application_date": "2023-12-15",
        }

        result = self.verifier.analyze(facts)

        self.assertEqual(
            result["status"], "ABSTAIN"
        )

    def test_independent_review_pending(self):

        result = self.verifier.analyze(self.facts)

        self.assertEqual(
            result["independent_review"],
            "PENDING",
        )

    def test_all_rules_processed(self):

        result = self.verifier.analyze(self.facts)

        self.assertEqual(
            result["rules_evaluated"], 3
        )


if __name__ == "__main__":
    unittest.main()
