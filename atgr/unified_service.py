from copy import deepcopy

from atgr.historical_reasoner import HistoricalReasoner
from atgr.binding_integrity import BindingIntegrityError


class UnifiedReasoningService:

    VERSION = "1.0.0"

    DOMAIN = "beijing_housing"

    LOAN_TYPE = "provident_fund"

    def __init__(self, engine=None):

        self.engine = (
            engine if engine is not None
            else HistoricalReasoner()
        )

    def health(self):

        return {
            "status": "READY",
            "version": self.VERSION,
            "supported_domains": [self.DOMAIN],
            "supported_loan_types": [self.LOAN_TYPE],
            "supported_dates": list(self.engine.DATES),
            "verification_scope": "Historical research",
            "independent_review": "PENDING",
        }

    def validate_request(self, payload):

        if not isinstance(payload, dict):
            raise ValueError("Expected JSON object")

        if payload.get("domain") != self.DOMAIN:

            return {
                "status": "UNSUPPORTED_DOMAIN",
                "candidate": None,
            }

        if payload.get("loan_type") != self.LOAN_TYPE:

            return {
                "status": "UNSUPPORTED_LOAN_TYPE",
                "candidate": None,
            }

        facts = payload.get("facts")

        if not isinstance(facts, dict):
            raise ValueError("Facts must be an object")

        allowed = set(
            self.engine.REQUIRED_SCOPE
        ) | {
            "application_date",
            "commercial_record_count",
        }

        unexpected = set(facts) - allowed

        if unexpected:
            raise ValueError(
                "Unexpected facts: "
                + ", ".join(sorted(unexpected))
            )

        return None

    def analyze(self, payload):

        rejected = self.validate_request(payload)

        if rejected is not None:
            return rejected

        try:

            result = self.engine.analyze(
                deepcopy(payload["facts"])
            )

        except BindingIntegrityError:

            return {
                "status": "INTEGRITY_FAILURE",
                "candidate": None,
            }

        return deepcopy({
            "api_version": self.VERSION,
            "domain": self.DOMAIN,
            "loan_type": self.LOAN_TYPE,
            **result,
        })

    def compare(self, payload):

        rejected = self.validate_request(payload)

        if rejected is not None:
            return rejected

        facts = deepcopy(payload["facts"])

        before = self.analyze({
            **payload,
            "facts": {
                **facts,
                "application_date": self.engine.DATES[0],
            },
        })

        after = self.analyze({
            **payload,
            "facts": {
                **facts,
                "application_date": self.engine.DATES[1],
            },
        })

        if "INTEGRITY_FAILURE" in (
            before["status"],
            after["status"],
        ):

            return {
                "status": "INTEGRITY_FAILURE",
                "candidate": None,
            }

        old = before.get("candidate")
        new = after.get("candidate")

        comparable = (
            old is not None
            and new is not None
        )

        removed_questions = sorted(
            set(before.get("missing_fields", []))
            - set(after.get("missing_fields", []))
        )

        comparison = self.engine.compare()

        return deepcopy({
            "api_version": self.VERSION,
            "status": (
                "MODEL_COMPARISON_AVAILABLE"
                if comparable
                else "COMPARISON_INCOMPLETE"
            ),
            "before": before,
            "after": after,
            "outcome_changed": (
                old != new if comparable else None
            ),
            "model_removed_questions": removed_questions,
            "lost_core_attributes":
                comparison["lost_core_attributes"],
            "operational_question_elimination":
                False,
            "review_status": "PENDING",
            "classification_only": True,
        })
