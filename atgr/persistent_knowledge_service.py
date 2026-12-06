from copy import deepcopy

from atgr.knowledge_registry import KnowledgeRegistry
from atgr.universal_knowledge_service import UniversalKnowledgeService


class PersistentKnowledgeService:

    VERSION = "1.0"

    def __init__(self, directory="knowledge/registry"):

        self.registry = KnowledgeRegistry(directory)
        self.engine = UniversalKnowledgeService()

    @staticmethod
    def validate_payload(payload):

        if not isinstance(payload, dict):
            raise ValueError("Expected JSON object")

    def register(self, payload):

        self.validate_payload(payload)

        return self.registry.register(
            payload.get("model")
        )

    def catalogue(self):

        return {
            "status": "CATALOGUE_READY",
            "registry_version": self.VERSION,
            "models": self.registry.catalogue(),
        }

    def retrieve(self, payload):

        self.validate_payload(payload)

        model_id = payload.get("model_id")
        model = self.registry.load(model_id)

        return {
            "status": "MODEL_RETRIEVED",
            "model_id": model_id,
            "model": model,
            "integrity": "PASS",
            "factual_verification": "NOT_ESTABLISHED",
            "acceptance_authorized": False,
        }

    def resolve(self, payload):

        self.validate_payload(payload)

        has_model = "model" in payload
        has_id = "model_id" in payload

        if has_model == has_id:
            raise ValueError(
                "Supply exactly one of model or model_id"
            )

        resolved = deepcopy(payload)

        if has_id:

            model_id = resolved.pop("model_id")

            resolved["model"] = self.registry.load(
                model_id
            )

        return resolved

    def analyze(self, payload):

        resolved = self.resolve(payload)

        result = self.engine.analyze(resolved)

        result["model_id"] = self.registry.identity(
            resolved["model"]
        )

        result["registered_model_used"] = (
            "model_id" in payload
        )

        return result

    def compare(self, payload):

        resolved = self.resolve(payload)

        result = self.engine.compare(resolved)

        result["model_id"] = self.registry.identity(
            resolved["model"]
        )

        result["registered_model_used"] = (
            "model_id" in payload
        )

        return result
