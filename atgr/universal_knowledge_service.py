"""Stateless, bounded model import and reasoning. Imported sources are unverified."""
import hashlib
import json
from copy import deepcopy
from math import prod
from atgr.context_engine import ContextDecisionEngine
from atgr.verification_router import VerificationRouter
from atgr.knowledge_dna import KnowledgeDNA


class UniversalKnowledgeService:
    MAX_ATTRIBUTES = 8
    MAX_CONTEXTS = 256
    MAX_VERSIONS = 8
    OUTCOMES = {
        "SUPPORTED",
        "UNSUPPORTED",
        "UNKNOWN",
        "CONFLICT",
    }

    UNRESOLVED_OUTCOMES = {
        "UNKNOWN",
        "CONFLICT",
    }

    def compile(self, model):
        if not isinstance(model, dict):
            raise ValueError("model must be an object")
        if model.get("schema_version") != "1.0":
            raise ValueError("Unsupported model schema version")
        for key in ("domain", "claim_id", "claim"):
            if not isinstance(model.get(key), str) or not model[key].strip() or len(model[key]) > 2000:
                raise ValueError("Invalid " + key)
        attrs = model.get("attributes")
        versions = model.get("versions")
        admissible = model.get("admissible")
        if not isinstance(attrs, dict) or not 1 <= len(attrs) <= self.MAX_ATTRIBUTES:
            raise ValueError("Invalid number of attributes")
        for key, values in attrs.items():
            if not isinstance(key, str) or not key or key == "outcome" or len(key) > 100:
                raise ValueError("Invalid attribute name")
            if not isinstance(values, list) or not values or len(values) > self.MAX_CONTEXTS:
                raise ValueError("Invalid attribute values")
            if any(type(v) not in (str, int, bool) or (isinstance(v, str) and (not v or len(v)>200)) for v in values):
                raise ValueError("Invalid attribute category")
        if prod(map(len, attrs.values())) > self.MAX_CONTEXTS:
            raise ValueError("Model exceeds context limit")
        if not isinstance(versions, dict) or not 1 <= len(versions) <= self.MAX_VERSIONS:
            raise ValueError("Invalid number of versions")
        if admissible is not None and (not isinstance(admissible, list) or len(admissible) > self.MAX_CONTEXTS or any(not isinstance(c, dict) for c in admissible)):
            raise ValueError("Invalid admissible contexts")
        for version, rows in versions.items():
            if not isinstance(version, str) or not version or len(version) > 100:
                raise ValueError("Invalid version name")
            if not isinstance(rows, list) or len(rows) > self.MAX_CONTEXTS:
                raise ValueError("Invalid decision rows")
            for row in rows:
                if not isinstance(row, dict) or set(row) != set(attrs) | {"outcome"}:
                    raise ValueError("Invalid row fields")
                if not isinstance(row["outcome"], str) or row["outcome"] not in self.OUTCOMES:
                    raise ValueError("Unsupported decision outcome")
        sources = model.get("sources", {})
        if not isinstance(sources, dict) or any(not isinstance(k, str) or not isinstance(v, str) for k, v in sources.items()):
            raise ValueError("Sources must map identifiers to text references")
        canonical = json.dumps(model, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")
        if len(canonical) > 30000:
            raise ValueError("Model exceeds import byte limit")
        normalized = json.loads(canonical.decode("utf-8"))

        engine = ContextDecisionEngine(
            normalized["attributes"],
            normalized["versions"],
            normalized.get("admissible"),
        )

        return engine, hashlib.sha256(canonical).hexdigest()

    @staticmethod
    def _model(payload):
        if not isinstance(payload, dict) or not isinstance(payload.get("model"), dict):
            raise ValueError("Expected an object containing model")
        return payload["model"]

    def validate(self, payload):
        model = self._model(payload)
        _, digest = self.compile(model)
        return {"status": "STRUCTURE_VALID", "model_sha256": digest,
                "domain": model["domain"], "claim_id": model["claim_id"],
                "versions": list(model["versions"]), "attributes": deepcopy(model["attributes"]),
                "context_count": len(next(iter(model["versions"].values()))),
                "source_review": "NOT_ESTABLISHED", "acceptance_authorized": False}

    def _analyze(self, engine, model, digest, version, facts):
        if not isinstance(version, str):
            raise ValueError("version must be a string")
        result = engine.analyze(version, facts)
        router = VerificationRouter()
        candidate = result.get("candidate")
        inspection = result.get("refinement", {}).get("inspection", {})
        common = {}
        if (candidate is not None and inspection.get("decision_preserving") is True
            and inspection.get("known_outcomes") == [candidate] and inspection.get("unresolved") is False):
            common["mathematical_validity"] = "PASS"
        if candidate is not None and result.get("compatible_contexts") and result.get("status") == "MODEL_SUPPORTED_CANDIDATE":
            common["contextual_applicability"] = "PASS"
        if result.get("status") in ("INVALID_CONTEXT", "OUTSIDE_MODELED_CONTEXT", "UNSUPPORTED_VERSION"):
            common["contextual_applicability"] = "FAIL"
        # Never accept user-provided verification statuses, links, or asserted hashes as proof.
        report = router.evaluate(common, {})
        report.update({"domain": model["domain"], "candidate": candidate,
                       "independent_review": "PENDING", "acceptance_authorized": False,
                       "assessment_origin": "IMPORTED_MODEL_STRUCTURE_ONLY"})
        result.update({"api_version": "1.4.0", "model_api_version": "1.0",
                       "domain": model["domain"], "claim_id": model["claim_id"], "claim": model["claim"],
                       "model_sha256": digest, "source_references": deepcopy(model.get("sources", {})),
                       "multi_route_verification": report, "independent_acceptance_authorized": False})
        return result

    def analyze(self, payload):
        model = self._model(payload)
        engine, digest = self.compile(model)
        return self._analyze(engine, model, digest, payload.get("version"), payload.get("facts", {}))

    def compare(self, payload):
        model = self._model(payload)
        engine, digest = self.compile(model)
        old, new = payload.get("before_version"), payload.get("after_version")
        if not isinstance(old, str) or not isinstance(new, str) or old not in model["versions"] or new not in model["versions"]:
            raise ValueError("Unknown comparison version")
        facts = payload.get("facts", {})
        before = self._analyze(engine, model, digest, old, facts)
        after = self._analyze(engine, model, digest, new, facts)
        blocked = any(r["multi_route_verification"]["status"] == "BLOCKED" for r in (before, after))
        b, a = before.get("candidate"), after.get("candidate")
        bq, aq = set(before.get("missing_fields", [])), set(after.get("missing_fields", []))
        # Only call a question removed/emerged when the other side has a unique outcome.
        removed = sorted(bq) if not blocked and b is None and a is not None and before.get("status") == "ASK" else []
        emerged = sorted(aq) if not blocked and a is None and b is not None and after.get("status") == "ASK" else []
        incomplete_model = any(
            row["outcome"] in self.UNRESOLVED_OUTCOMES
            for version in (old, new)
            for row in model["versions"][version]
        )

        if incomplete_model:
            removed = []
            emerged = []

        dna = None

        if not blocked and not incomplete_model:
            dna = KnowledgeDNA.compare(
                model,
                old,
                new,
                facts,
            )

        return {"status": "COMPARISON_BLOCKED" if blocked else "MODEL_COMPARISON",
                "knowledge_dna": dna,
                "model_completeness": (
                    "INCOMPLETE"
                    if incomplete_model
                    else "COMPLETE"
                ),
                "knowledge_dna_status": (
                    "BLOCKED"
                    if blocked
                    else "WITHHELD_INCOMPLETE_MODEL"
                    if incomplete_model
                    else "MEASURED"
                ),
                "model_api_version": "1.0", "model_sha256": digest,
                "before": before, "after": after,
                "outcome_changed": (b != a) if not blocked and b is not None and a is not None else None,
                "model_removed_questions": removed, "model_emerged_questions": emerged,
                "operational_question_elimination": False,
                "temporal_reducts": engine.compare_versions(old, new) if not blocked and not incomplete_model else None,
                "acceptance_authorized": False}
