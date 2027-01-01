from enum import Enum


class GateState(str, Enum):

    PASS = "PASS"
    FAIL = "FAIL"
    UNKNOWN = "UNKNOWN"


class VerificationGate:

    REQUIRED_CHECKS = (
        "mathematical_validity",
        "source_integrity",
        "semantic_support",
        "contextual_applicability",
        "evidential_completeness",
    )

    def evaluate(self, checks):

        normalized = {}

        for name in self.REQUIRED_CHECKS:

            value = checks.get(
                name, "UNKNOWN"
            )

            normalized[name] = (
                GateState(value).value
            )

        failed = [
            name
            for name, status in normalized.items()
            if status == "FAIL"
        ]

        unresolved = [
            name
            for name, status in normalized.items()
            if status == "UNKNOWN"
        ]

        if failed:

            status = "BLOCKED"

        elif unresolved:

            status = "INCOMPLETE"

        else:

            status = "ALL_REQUIRED_CHECKS_PASSED"

        return {
            "status": status,
            "checks": normalized,
            "failed_checks": failed,
            "unresolved_checks": unresolved,
            "all_checks_passed": (
                not failed and not unresolved
            ),
        }

    def semantic_gate(self, profile):

        status = profile.get("status")

        if status in (
            "SEMANTIC_DISAGREEMENT",
            "CONTRADICTION_DETECTED",
        ):
            return "FAIL"

        if status == "CONSISTENT_SUPPORT":

            if profile.get("search_complete"):
                return "PASS"

        return "UNKNOWN"

    def question_elimination_gate(
        self,
        comparison,
        source_review,
        scope_match,
    ):

        if not isinstance(comparison, dict):
            raise ValueError("Invalid mathematical comparison")

        mathematical = (
            comparison.get(
                "mathematical_comparison_complete"
            ) is True
            and comparison.get(
                "mathematical_preservation_assessed"
            ) is True
        )

        removable = comparison.get(
            "lost_reduct_relevance", []
        )

        if not isinstance(removable, list):
            raise ValueError("Invalid removable attributes")

        # Caller declarations are not authenticated evidence.
        # No trusted reviewer authentication is configured yet.

        obligations = [
            "AUTHENTICATED_INDEPENDENT_REVIEW",
            "VERIFIED_EVIDENCE_SCOPE",
            "SOURCE_AUTHENTICITY",
        ]

        if not mathematical:
            obligations.append(
                "COMPLETE_MATHEMATICAL_COMPARISON"
            )

        if not removable:
            obligations.append(
                "IDENTIFIED_REDUNDANT_ATTRIBUTES"
            )

        return {
            "gate_version": "2.0",
            "mathematical_preservation": mathematical,
            "model_removed_attributes": (
                removable if mathematical else []
            ),
            "source_review_passed": False,
            "scope_confirmed": False,
            "review_status_declared": (
                source_review
                if isinstance(source_review, str)
                else "UNTRUSTED_REVIEW_METADATA"
            ),
            "scope_match_declared": scope_match is True,
            "independent_review_authenticated": False,
            "operationally_allowed": False,
            "factual_acceptance_authorized": False,
            "unresolved_obligations": obligations,
            "status": "REVIEW_OR_SCOPE_REQUIRED",
        }
