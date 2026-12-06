import unittest

from copy import deepcopy
from unittest.mock import Mock

from atgr.evidence_scope_binding import (
    EvidenceScopeBinding,
)

from atgr.context_gated_semantic import (
    ContextGatedSemanticVerifier,
)


class TestContextGatedSemantic(unittest.TestCase):

    def setUp(self):

        self.source = {
            "source_id": "S1",
            "text": "Version 1 supports desktop.",
        }

        self.universe = {
            "version": ["v1", "v2"],
            "platform": ["desktop", "mobile"],
        }

        self.scope = {
            "version": ["v1"],
            "platform": ["desktop"],
        }

        self.binder = EvidenceScopeBinding()

        self.annotation = self.binder.bind(
            self.source,
            self.source["text"],
            self.universe,
            self.scope,
            "test_reviewer",
        )

        self.semantic = Mock()

        self.semantic.verify.return_value = {
            "status": "SEMANTIC_SUPPORT",
            "prediction": "entailment",
            "confidence": 0.99,
        }

        self.verifier = (
            ContextGatedSemanticVerifier(
                self.semantic
            )
        )

    def evaluate(self, scope, annotation=None):

        return self.verifier.evaluate(
            self.source,
            self.annotation
            if annotation is None
            else annotation,
            "The feature is supported.",
            scope,
        )

    def test_binding_integrity(self):

        result = self.binder.validate(
            self.source,
            self.annotation,
        )

        self.assertTrue(
            result["integrity_pass"]
        )

    def test_full_applicability(self):

        result = self.evaluate(self.scope)

        self.assertEqual(
            result["assessment"],
            "CONDITIONAL_SUPPORT",
        )

        self.semantic.verify.assert_called_once()

    def test_temporal_mismatch(self):

        result = self.evaluate({
            "version": ["v2"],
            "platform": ["desktop"],
        })

        self.assertEqual(
            result["assessment"], "UNKNOWN"
        )

        self.semantic.verify.assert_not_called()

    def test_contextual_mismatch(self):

        result = self.evaluate({
            "version": ["v1"],
            "platform": ["mobile"],
        })

        self.assertEqual(
            result["status"],
            "DISJOINT_SCOPES",
        )

        self.semantic.verify.assert_not_called()

    def test_partial_scope(self):

        result = self.evaluate({
            "version": ["v1"],
            "platform": ["desktop", "mobile"],
        })

        self.assertEqual(
            result["status"],
            "PARTIAL_APPLICABILITY",
        )

        self.assertEqual(
            result["applicability"][
                "claim_coverage"
            ],
            0.5,
        )

        self.semantic.verify.assert_not_called()

    def test_unknown_scope(self):

        result = self.evaluate(None)

        self.assertEqual(
            result["assessment"], "UNKNOWN"
        )

        self.semantic.verify.assert_not_called()

    def test_missing_annotation(self):

        result = self.verifier.evaluate(
            self.source,
            None,
            "The feature is supported.",
            self.scope,
        )

        self.assertEqual(
            result["status"],
            "SCOPE_REVIEW_REQUIRED",
        )

        self.semantic.verify.assert_not_called()

    def test_modified_scope(self):

        annotation = deepcopy(self.annotation)

        annotation["evidence_scope"][
            "platform"
        ] = ["mobile"]

        result = self.evaluate(
            self.scope,
            annotation,
        )

        self.assertEqual(
            result["status"],
            "INVALID_SCOPE_BINDING",
        )

        self.semantic.verify.assert_not_called()

    def test_modified_source(self):

        self.source["text"] += " Additional text."

        result = self.evaluate(self.scope)

        self.assertEqual(
            result["status"],
            "INVALID_SCOPE_BINDING",
        )

        self.semantic.verify.assert_not_called()

    def test_fabricated_quote(self):

        with self.assertRaises(ValueError):

            self.binder.bind(
                self.source,
                "An invented quotation.",
                self.universe,
                self.scope,
                "test_reviewer",
            )

    def test_conditional_contradiction(self):

        self.semantic.verify.return_value = {
            "status": "SEMANTIC_CONTRADICTION",
        }

        result = self.evaluate(self.scope)

        self.assertEqual(
            result["assessment"],
            "CONDITIONAL_CONTRADICTION",
        )

    def test_inconclusive_semantics(self):

        self.semantic.verify.return_value = {
            "status": "INCONCLUSIVE",
        }

        result = self.evaluate(self.scope)

        self.assertEqual(
            result["assessment"], "UNKNOWN"
        )

    def test_no_authenticated_review_claim(self):

        result = self.evaluate(self.scope)

        self.assertFalse(
            result[
                "independent_review_authenticated"
            ]
        )

    def test_no_factual_acceptance(self):

        result = self.evaluate(self.scope)

        self.assertFalse(
            result[
                "factual_acceptance_authorized"
            ]
        )


if __name__ == "__main__":

    unittest.main()
