from atgr.unified_service import UnifiedReasoningService
from atgr.software_reasoner import SoftwareReasoner


class MultiDomainService(UnifiedReasoningService):

    VERSION = "1.2.0"

    def __init__(self):

        super().__init__()

        self.software = SoftwareReasoner()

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

            return result

        return super().analyze(payload)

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

            return result

        return super().compare(payload)
