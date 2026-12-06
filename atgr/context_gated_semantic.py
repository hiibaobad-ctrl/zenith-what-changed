from atgr.contextual_applicability import (
    ContextualApplicabilityGate,
)

from atgr.evidence_scope_binding import (
    EvidenceScopeBinding,
)


class ContextGatedSemanticVerifier:

    VERSION = "1.1"

    def __init__(self, semantic_verifier):
        self.semantic = semantic_verifier
        self.gate = ContextualApplicabilityGate()
        self.binding = EvidenceScopeBinding()

    @staticmethod
    def _map_assessment(result):
        mapping = {
            "SEMANTIC_SUPPORT": "CONDITIONAL_SUPPORT",
            "SEMANTIC_CONTRADICTION": "CONDITIONAL_CONTRADICTION",
            "INSUFFICIENT_SUPPORT": "UNKNOWN",
            "INCONCLUSIVE": "UNKNOWN",
        }
        return mapping.get(result.get("status"), "UNKNOWN")

    def evaluate(
        self,
        source,
        annotation,
        hypothesis,
        hypothesis_scope,
        diagnostic_only=False,
    ):

        if type(diagnostic_only) is not bool:
            raise ValueError("diagnostic_only must be boolean")

        if (
            not isinstance(hypothesis, str)
            or not hypothesis.strip()
            or len(hypothesis) > 4000
        ):
            raise ValueError("Invalid hypothesis")

        base = {
            "ceag_version": self.VERSION,
            "semantic_evaluated": False,
            "semantic_evaluation_permitted": False,
            "diagnostic_only": diagnostic_only,
            "raw_nli": None,
            "applicability": None,
            "independent_review_authenticated": False,
            "factual_acceptance_authorized": False,
            "scope_review_assumed": False,
        }

        if annotation is None:
            return {
                **base,
                "status": "SCOPE_REVIEW_REQUIRED",
                "assessment": "UNKNOWN",
            }

        try:
            binding = self.binding.validate(source, annotation)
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

        if applicability["status"] != "FULL_APPLICABILITY":
            return {
                **base,
                "status": applicability["status"],
                "assessment": "UNKNOWN",
            }

        permitted = (
            binding.get("independent_review_authenticated")
            is True
            and binding.get("source_authenticity_established")
            is True
            and applicability.get("semantic_evaluation_permitted")
            is True
            and applicability.get("scope_provenance_verified")
            is True
        )

        if not permitted and not diagnostic_only:
            return {
                **base,
                "status": "SCOPE_REVIEW_REQUIRED",
                "assessment": "UNKNOWN",
                "semantic_evaluation_blocked": True,
            }

        result = self.semantic.verify(
            annotation["quote"],
            hypothesis,
        )

        mapped = self._map_assessment(result)

        if not permitted:
            return {
                **base,
                "status": "DIAGNOSTIC_ONLY_UNAUTHENTICATED_SCOPE",
                "assessment": "UNKNOWN",
                "diagnostic_assessment": mapped,
                "semantic_evaluated": True,
                "raw_nli": result,
                "assessment_origin": "NON_AUTHORITATIVE_DIAGNOSTIC",
                "semantic_evaluation_blocked_for_verification": True,
            }

        return {
            **base,
            "status": "CONDITIONAL_SEMANTIC_ASSESSMENT",
            "assessment": mapped,
            "semantic_evaluated": True,
            "semantic_evaluation_permitted": True,
            "raw_nli": result,
            "assessment_origin": "AUTHENTICATED_SCOPE_PLUS_NLI",
            "independent_review_authenticated": True,
            "factual_acceptance_authorized": False,
        }
