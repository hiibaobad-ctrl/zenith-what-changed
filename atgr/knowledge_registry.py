import hashlib
import json
import os
import re
import tempfile

from pathlib import Path
from copy import deepcopy

from atgr.universal_knowledge_service import UniversalKnowledgeService


class KnowledgeRegistry:

    MAX_BYTES = 30000

    def __init__(self, directory="knowledge/registry"):

        self.directory = Path(directory)
        self.directory.mkdir(
            parents=True,
            exist_ok=True,
        )

    @staticmethod
    def canonical(model):

        return json.dumps(
            model,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8")

    @classmethod
    def identity(cls, model):

        return hashlib.sha256(
            cls.canonical(model)
        ).hexdigest()

    @classmethod
    def validate(cls, model):

        engine, digest = UniversalKnowledgeService().compile(
            model
        )

        if digest != cls.identity(model):
            raise ValueError("Model identity mismatch")

        return engine

    def path_for(self, model_id):

        if (
            not isinstance(model_id, str)
            or not re.fullmatch(
                r"[0-9a-f]{64}", model_id
            )
        ):
            raise ValueError("Invalid model identifier")

        return self.directory / f"{model_id}.json"

    def register(self, model):

        model = deepcopy(model)

        self.validate(model)

        raw = self.canonical(model)
        model_id = self.identity(model)
        target = self.path_for(model_id)

        created = not target.exists()

        if not created:

            self.load(model_id)

        else:

            temporary = None

            try:

                with tempfile.NamedTemporaryFile(
                    dir=self.directory,
                    delete=False,
                ) as handle:

                    temporary = Path(handle.name)

                    handle.write(raw)
                    handle.flush()

                    os.fsync(handle.fileno())

                os.replace(temporary, target)

            finally:

                if temporary and temporary.exists():
                    temporary.unlink()

        return {
            "status": "MODEL_REGISTERED",
            "model_id": model_id,
            "created": created,
            "domain": model["domain"],
            "claim_id": model["claim_id"],
            "claim": model["claim"],
            "versions": list(model["versions"]),
            "attribute_count": len(model["attributes"]),
            "structural_validation": "PASS",
            "factual_verification": "NOT_ESTABLISHED",
            "independent_review": "PENDING",
            "acceptance_authorized": False,
        }

    def load(self, model_id):

        path = self.path_for(model_id)

        if not path.is_file():
            raise ValueError("Unknown model identifier")

        if path.stat().st_size > self.MAX_BYTES:
            raise ValueError("Stored model exceeds size limit")

        try:

            model = json.loads(
                path.read_text(encoding="utf-8")
            )

        except (UnicodeError, json.JSONDecodeError) as exc:

            raise ValueError(
                "Stored model cannot be decoded"
            ) from exc

        if self.identity(model) != model_id:
            raise ValueError("Model integrity mismatch")

        self.validate(model)

        return deepcopy(model)

    def catalogue(self):

        records = []

        for path in sorted(
            self.directory.glob("*.json")
        ):

            try:

                model = self.load(path.stem)

                records.append({
                    "model_id": path.stem,
                    "domain": model["domain"],
                    "claim_id": model["claim_id"],
                    "claim": model["claim"],
                    "versions": list(model["versions"]),
                    "integrity": "PASS",
                    "factual_verification":
                        "NOT_ESTABLISHED",
                })

            except ValueError as exc:

                records.append({
                    "model_id": path.stem,
                    "integrity": "FAIL",
                    "error": str(exc),
                })

        return records
