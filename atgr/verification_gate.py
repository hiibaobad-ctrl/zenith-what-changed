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

        mathematical = comparison.get(
            "safe_for_question_elimination",
            False,
        )

        review_passed = (
            source_review == "REVIEWED"
        )

        allowed = (
            mathematical
            and review_passed
            and scope_match is True
        )

        return {
            "mathematical_preservation":
                mathematical,
            "source_review_passed":
                review_passed,
            "scope_confirmed":
                scope_match is True,
            "operationally_allowed":
                allowed,
            "status": (
                "ALLOWED_WITHIN_REVIEWED_MODEL"
                if allowed
                else "REVIEW_OR_SCOPE_REQUIRED"
            ),
        }
