from atgr.contextual_applicability import (
    ContextualApplicabilityGate,
)

from atgr.evidence_scope_binding import (
    EvidenceScopeBinding,
)


class ContextGatedSemanticVerifier:

    VERSION = "1.0"

    def __init__(self, semantic_verifier):

        self.semantic = semantic_verifier
        self.gate = ContextualApplicabilityGate()
        self.binding = EvidenceScopeBinding()

    def evaluate(
        self,
        source,
        annotation,
        hypothesis,
        hypothesis_scope,
    ):

        if (
            not isinstance(hypothesis, str)
            or not hypothesis.strip()
            or len(hypothesis) > 4000
        ):

            raise ValueError("Invalid hypothesis")

        base = {
            "ceag_version": self.VERSION,
            "semantic_evaluated": False,
            "raw_nli": None,
            "applicability": None,
            "independent_review_authenticated":
                False,
            "factual_acceptance_authorized":
                False,
        }

        if annotation is None:

            return {
                **base,
                "status": "SCOPE_REVIEW_REQUIRED",
                "assessment": "UNKNOWN",
            }

        try:

            binding = self.binding.validate(
                source,
                annotation,
            )

        except (ValueError, TypeError, KeyError):

            return {
                **base,
                "status": "INVALID_SCOPE_BINDING",
                "assessment": "UNKNOWN",
            }

        if not binding["integrity_pass"]:

            return {
                **base,
                "status": "INVALID_SCOPE_BINDING",
                "assessment": "UNKNOWN",
                "binding": binding,
            }

        applicability = self.gate.evaluate(
            annotation["universe"],
            annotation["evidence_scope"],
            hypothesis_scope,
        )

        base["binding"] = binding
        base["applicability"] = applicability

        if applicability["status"] != (
            "FULL_APPLICABILITY"
        ):

            return {
                **base,
                "status":
                    applicability["status"],
                "assessment": "UNKNOWN",
            }

        result = self.semantic.verify(
            annotation["quote"],
            hypothesis,
        )

        mapping = {
            "SEMANTIC_SUPPORT":
                "CONDITIONAL_SUPPORT",
            "SEMANTIC_CONTRADICTION":
                "CONDITIONAL_CONTRADICTION",
            "INSUFFICIENT_SUPPORT":
                "UNKNOWN",
            "INCONCLUSIVE":
                "UNKNOWN",
        }

        return {
            **base,
            "status":
                "CONDITIONAL_SEMANTIC_ASSESSMENT",
            "assessment": mapping.get(
                result.get("status"),
                "UNKNOWN",
            ),
            "semantic_evaluated": True,
            "raw_nli": result,
            "assessment_origin":
                "DECLARED_REVIEWED_SCOPE_PLUS_NLI",
            "scope_review_assumed": True,
            "factual_acceptance_authorized":
                False,
        }
