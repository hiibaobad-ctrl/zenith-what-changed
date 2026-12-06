import requests

from atgr.proposal_provider import OllamaProvider
from atgr.knowledge_proposal_service import KnowledgeProposalService


class LocalAIService:

    def __init__(self, model="qwen3:8b"):

        self.model = model
        self.endpoint = "http://127.0.0.1:11434"

        self.provider = OllamaProvider(
            model=self.model
        )

        self.service = KnowledgeProposalService(
            self.provider
        )

    def status(self):

        result = {
            "provider": "ollama",
            "configured_model": self.model,
            "available": False,
            "installed_models": [],
            "automatic_execution": False,
        }

        try:

            response = requests.get(
                self.endpoint + "/api/tags",
                timeout=3,
                allow_redirects=False,
            )

            response.raise_for_status()

            data = response.json()

            models = [
                item["name"]
                for item in data.get("models", [])
                if isinstance(item, dict)
                and isinstance(item.get("name"), str)
            ]

            result["installed_models"] = models

            result["available"] = (
                self.model in models
            )

            result["status"] = (
                "AI_READY"
                if result["available"]
                else "MODEL_NOT_INSTALLED"
            )

        except (requests.RequestException, ValueError):

            result["status"] = (
                "LOCAL_AI_UNAVAILABLE"
            )

        return result

    def propose(self, payload):

        availability = self.status()

        if not availability["available"]:

            return {
                "status": "AI_UNAVAILABLE",
                "provider_status": availability,
                "model": None,
                "automatic_execution": False,
                "acceptance_authorized": False,
            }

        try:

            return self.service.propose(payload)

        except requests.RequestException:

            return {
                "status": "AI_PROVIDER_FAILURE",
                "model": None,
                "automatic_execution": False,
                "acceptance_authorized": False,
            }

        except ValueError as exc:

            return {
                "status": "AI_PROPOSAL_REJECTED",
                "reason": str(exc),
                "model": None,
                "automatic_execution": False,
                "acceptance_authorized": False,
            }
