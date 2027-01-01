import json

from abc import ABC, abstractmethod


class ProposalProvider(ABC):

    @abstractmethod
    def generate(self, messages):

        raise NotImplementedError


class ProposalParser:

    MAX_RESPONSE_CHARS = 30000

    @classmethod
    def parse(cls, response):

        if not isinstance(response, str):
            raise ValueError(
                "Provider response must be text"
            )

        if len(response) > cls.MAX_RESPONSE_CHARS:
            raise ValueError(
                "Provider response exceeds limit"
            )

        text = response.strip()

        if text.startswith("```json") and text.endswith("```"):

            text = text[7:-3].strip()

        elif text.startswith("```") and text.endswith("```"):

            text = text[3:-3].strip()

        def reject_constant(value):

            raise ValueError(
                "Invalid JSON constant: " + value
            )

        def reject_duplicate_keys(pairs):

            result = {}

            for key, value in pairs:

                if key in result:
                    raise ValueError(
                        "Duplicate JSON key: " + key
                    )

                result[key] = value

            return result

        try:

            proposal = json.loads(
                text,
                parse_constant=reject_constant,
                object_pairs_hook=reject_duplicate_keys,
            )

        except json.JSONDecodeError as exc:

            raise ValueError(
                "Provider returned invalid JSON"
            ) from exc

        if not isinstance(proposal, dict):
            raise ValueError(
                "Proposal must be an object"
            )

        return proposal


class OllamaProvider(ProposalProvider):

    def __init__(
        self,
        model="qwen3:8b",
        endpoint="http://127.0.0.1:11434",
        timeout=120,
    ):

        if endpoint.rstrip("/") not in (
            "http://127.0.0.1:11434",
            "http://localhost:11434",
        ):
            raise ValueError(
                "Only local Ollama endpoints are allowed"
            )

        self.endpoint = endpoint.rstrip("/")
        self.model = model
        self.timeout = timeout

    def generate(self, messages):

        import requests

        response = requests.post(
            self.endpoint + "/api/chat",
            json={
                "model": self.model,
                "messages": messages,
                "stream": False,
                "format": "json",
                "think": False,
                "options": {
                    "temperature": 0,
                    "num_predict": 2048,
                },
            },
            timeout=self.timeout,
            allow_redirects=False,
        )

        response.raise_for_status()

        result = response.json()

        content = result.get(
            "message", {}
        ).get("content")

        if not isinstance(content, str):
            raise ValueError(
                "Invalid local model response"
            )

        return content


class FixtureProvider(ProposalProvider):

    """Deterministic provider for integration tests only."""

    def __init__(self, response):

        self.response = response

    def generate(self, messages):

        return self.response
