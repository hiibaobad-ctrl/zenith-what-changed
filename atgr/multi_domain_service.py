from atgr.evidence_adapter import EvidenceAdapter

from atgr.unified_service import UnifiedReasoningService
from atgr.software_reasoner import SoftwareReasoner


class MultiDomainService(UnifiedReasoningService):

    VERSION = "1.4.0"

    def __init__(self):

        super().__init__()

        self.software = SoftwareReasoner()
        self.evidence_adapter = EvidenceAdapter()

    def health(self):

        result = super().health()

        result["natural_language_ingestion"] = {
            "endpoint": "/api/ingest",
            "languages": ["en", "zh"],
            "method": "conservative_lexical_extraction",
            "confirmation_required": True,
            "automatic_execution": False,
        }


        result["supported_domains"] = [
            "beijing_housing",
            "python_asyncio",
        ]

        result["domain_capabilities"] = {
            "beijing_housing": {
                "loan_types": ["provident_fund"],
                "dates": list(self.engine.DATES),
            },
            "python_asyncio": {
                "claim_id": self.software.CLAIM_ID,
                "versions": ["3.7", "3.11"],
                "attributes": [
                    "platform",
                    "event_loop",
                ],
            },
        }

        return result

    def validate_software_request(self, payload):

        if payload.get("claim_id") != self.software.CLAIM_ID:
            raise ValueError("Unsupported software claim")

        if not isinstance(payload.get("facts"), dict):
            raise ValueError("Facts must be an object")

    def attach_verification(self, result, domain):

        report = self.evidence_adapter.evaluate(
            domain, result
        )

        result["multi_route_verification"] = report

        if (
            report["status"] == "BLOCKED"
            and result.get("candidate") is not None
        ):

            original = result["candidate"]

            result["model_candidate"] = original
            result["candidate"] = None
            result["status"] = "VERIFICATION_BLOCKED"

            report["model_candidate"] = original
            report["candidate"] = None
            report["acceptance_authorized"] = False

        return result

    @staticmethod
    def enforce_comparison_veto(result):

        blocked = any(
            result.get(side, {})
            .get("multi_route_verification", {})
            .get("status") == "BLOCKED"
            for side in ("before", "after")
        )

        if blocked:

            result["status"] = "COMPARISON_BLOCKED"
            result["outcome_changed"] = None
            result["model_removed_questions"] = []
            result["operational_question_elimination"] = False

        return result

    def analyze(self, payload):

        if not isinstance(payload, dict):
            raise ValueError("Expected JSON object")

        if payload.get("domain") == "python_asyncio":

            self.validate_software_request(payload)

            result = self.software.analyze(
                payload.get("version"),
                payload["facts"],
            )

            result["api_version"] = self.VERSION

            return self.attach_verification(
                result, "python_asyncio"
            )

        result = super().analyze(payload)

        return self.attach_verification(
            result, "beijing_housing"
        ) if payload.get("domain") == "beijing_housing" else result

    def compare(self, payload):

        if not isinstance(payload, dict):
            raise ValueError("Expected JSON object")

        if payload.get("domain") == "python_asyncio":

            self.validate_software_request(payload)

            before = payload.get("before_version", "3.7")
            after = payload.get("after_version", "3.11")

            if before not in ("3.7", "3.11"):
                raise ValueError("Unsupported before version")

            if after not in ("3.7", "3.11"):
                raise ValueError("Unsupported after version")

            result = self.software.compare(
                before,
                after,
                payload["facts"],
            )

            result["api_version"] = self.VERSION

            for side in ("before", "after"):

                if side in result:

                    result[side] = self.attach_verification(
                        result[side],
                        "python_asyncio",
                    )

            return self.enforce_comparison_veto(
                result
            )

        return self.enforce_comparison_veto(
            super().compare(payload)
        )
