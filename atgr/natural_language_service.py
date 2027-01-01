from atgr.claim_ingestion import ClaimIngestor
from atgr.ingestion_guard import IngestionGuard


class NaturalLanguageService:

    def __init__(self):

        self.ingestor = ClaimIngestor()
        self.guard = IngestionGuard()

    def ingest(self, payload):

        if not isinstance(payload, dict):

            raise ValueError("Expected JSON object")

        text = payload.get("text")

        if not isinstance(text, str):

            raise ValueError("Text must be a string")

        if not text.strip():

            raise ValueError("Text cannot be empty")

        if len(text) > 12000:

            raise ValueError("Input exceeds length limit")

        result = self.ingestor.ingest(text)

        result = self.guard.evaluate(result)

        return {
            "ingestion_version": "1.0.0",
            "supported_scope": [
                "beijing_housing",
                "python_asyncio",
            ],
            **result,
        }
