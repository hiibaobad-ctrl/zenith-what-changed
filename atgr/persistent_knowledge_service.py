from copy import deepcopy
from pathlib import Path

from atgr.evidence_snapshot_store import EvidenceSnapshotStore

from atgr.knowledge_registry import KnowledgeRegistry
from atgr.universal_knowledge_service import UniversalKnowledgeService


class PersistentKnowledgeService:

    VERSION = "1.1"

    def __init__(
        self,
        directory="knowledge/registry",
        evidence_directory=None,
    ):

        self.registry = KnowledgeRegistry(directory)
        self.engine = UniversalKnowledgeService()

        if evidence_directory is None:
            evidence_directory = Path(directory).parent / (
                Path(directory).name + "_evidence"
            )

        self.snapshots = EvidenceSnapshotStore(
            evidence_directory
        )

    @staticmethod
    def validate_payload(payload):

        if not isinstance(payload, dict):
            raise ValueError("Expected JSON object")

    @staticmethod
    def _evidence_manifest(model):

        if not isinstance(model, dict):
            raise ValueError("Invalid model")

        if "evidence_manifest" not in model:
            return None

        manifest = model["evidence_manifest"]

        if (
            not isinstance(manifest, dict)
            or not 1 <= len(manifest) <= 12
        ):
            raise ValueError("Invalid evidence manifest")

        references = model.get("sources")

        if (
            not isinstance(references, dict)
            or set(references) != set(manifest)
        ):
            raise ValueError(
                "Evidence manifest does not match model sources"
            )

        for source_id, digest in manifest.items():

            if (
                not isinstance(source_id, str)
                or not source_id.strip()
                or len(source_id) > 100
            ):
                raise ValueError("Invalid evidence source identifier")

            if (
                not isinstance(digest, str)
                or len(digest) != 64
                or any(
                    char not in "0123456789abcdef"
                    for char in digest
                )
            ):
                raise ValueError("Invalid evidence fingerprint")

        for reference in references.values():

            if (
                not isinstance(reference, str)
                or not reference.strip()
            ):
                raise ValueError("Invalid source reference")

        return manifest

    def register(self, payload):

        self.validate_payload(payload)

        model = payload.get("model")

        self.registry.validate(model)

        manifest = self._evidence_manifest(model)

        if manifest is None:

            if (
                "sources" in payload
                and payload["sources"] not in (None, [])
            ):
                raise ValueError(
                    "Sources supplied for model without evidence manifest"
                )

            report = self.evidence_report(model)
            evidence_integrity = "NOT_APPLICABLE"

        else:

            if "sources" not in payload:
                raise ValueError(
                    "Evidence-bound model requires all source documents"
                )

            report = self.persist_sources(
                model,
                payload["sources"],
            )

            if not report["complete"]:
                raise ValueError(
                    "Evidence snapshots are incomplete"
                )

            evidence_integrity = "PASS"

        # Register only after every required snapshot is verified.
        result = self.registry.register(model)

        result["evidence_snapshot_report"] = report
        result["model_integrity"] = "PASS"
        result["evidence_integrity"] = evidence_integrity
        result["integrity"] = "PASS"
        result["integrity_scope"] = (
            "MODEL_AND_EVIDENCE"
            if manifest is not None
            else "MODEL_ONLY"
        )

        return result

    def persist_sources(self, model, sources):

        manifest = self._evidence_manifest(model)

        if manifest is None:
            raise ValueError("Model has no evidence manifest")

        if (
            not isinstance(sources, list)
            or len(sources) != len(manifest)
        ):
            raise ValueError(
                "Source collection does not match evidence manifest"
            )

        prepared = []
        seen = set()

        # Validate the entire collection before writing any snapshots.
        for source in sources:

            if not isinstance(source, dict):
                raise ValueError("Invalid source")

            source_id = source.get("source_id")
            source_text = source.get("text")

            if not isinstance(source_id, str):
                raise ValueError("Invalid source identifier")

            if source_id not in manifest:
                raise ValueError("Source not bound to model")

            model_sources = model.get("sources")

            if (
                not isinstance(model_sources, dict)
                or not isinstance(source.get("reference"), str)
                or source["reference"] != model_sources.get(source_id)
            ):
                raise ValueError("Source reference mismatch")

            if source_id in seen:
                raise ValueError("Duplicate snapshot source")

            seen.add(source_id)

            self.snapshots.validate_text(source_text)

            digest = self.snapshots.digest(source_text)

            if digest != manifest[source_id]:
                raise ValueError("Source fingerprint mismatch")

            prepared.append((source_id, source_text, digest))

        if seen != set(manifest):
            raise ValueError(
                "Source collection does not match evidence manifest"
            )

        # All source identities and fingerprints have now been checked.
        for source_id, source_text, digest in prepared:

            self.snapshots.put(
                source_text,
                expected_digest=digest,
            )

        report = self.evidence_report(model)

        if not report["complete"]:
            raise ValueError(
                "Evidence snapshots are incomplete"
            )

        return report

    def evidence_report(self, model, include_text=False):

        manifest = self._evidence_manifest(model)

        if manifest is None:

            return {
                "snapshot_store_version": self.snapshots.VERSION,
                "status": "NOT_APPLICABLE",
                "source_count": 0,
                "available_count": 0,
                "missing_count": 0,
                "invalid_count": 0,
                "snapshot_coverage": None,
                "complete": False,
                "integrity": "NOT_APPLICABLE",
                "sources": [],
                "source_authenticity": "NOT_ESTABLISHED",
                "factual_verification": "NOT_ESTABLISHED",
                "acceptance_authorized": False,
            }

        records = []

        for source_id, digest in sorted(manifest.items()):

            record = {
                "source_id": source_id,
                "reference": model["sources"][source_id],
                **self.snapshots.inspect(digest),
            }

            if include_text and record["integrity"] == "PASS":

                record["text"] = self.snapshots.load(digest)

            records.append(record)

        available = sum(
            item["integrity"] == "PASS"
            for item in records
        )

        total = len(records)

        missing = sum(
            item["status"] == "MISSING"
            for item in records
        )

        invalid = sum(
            item["status"] == "INVALID"
            for item in records
        )

        complete = total > 0 and available == total

        if complete:
            status = "COMPLETE"
            integrity = "PASS"

        elif invalid:
            status = "INVALID"
            integrity = "FAIL"

        else:
            status = "INCOMPLETE"
            integrity = "UNKNOWN"

        return {
            "snapshot_store_version": self.snapshots.VERSION,
            "status": status,
            "source_count": total,
            "available_count": available,
            "missing_count": missing,
            "invalid_count": invalid,
            "snapshot_coverage": available / total,
            "complete": complete,
            "integrity": integrity,
            "sources": records,
            "source_authenticity": "NOT_ESTABLISHED",
            "factual_verification": "NOT_ESTABLISHED",
            "acceptance_authorized": False,
        }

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

        report = self.evidence_report(
            model,
            include_text=(
                payload.get("include_evidence") is True
            ),
        )

        if report["status"] == "NOT_APPLICABLE":
            evidence_integrity = "NOT_APPLICABLE"
            overall_integrity = "PASS"

        elif report["integrity"] == "PASS":
            evidence_integrity = "PASS"
            overall_integrity = "PASS"

        elif report["integrity"] == "FAIL":
            evidence_integrity = "FAIL"
            overall_integrity = "FAIL"

        else:
            evidence_integrity = "INCOMPLETE"
            overall_integrity = "INCOMPLETE"

        return {
            "status": "MODEL_RETRIEVED",
            "model_id": model_id,
            "model": model,
            "evidence_snapshot_report": report,
            "model_integrity": "PASS",
            "evidence_integrity": evidence_integrity,
            "integrity": overall_integrity,
            "integrity_scope": (
                "MODEL_AND_EVIDENCE"
                if report["status"] != "NOT_APPLICABLE"
                else "MODEL_ONLY"
            ),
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
