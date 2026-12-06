import hashlib
import json

from itertools import product
from math import prod

from atgr.universal_knowledge_service import (
    UniversalKnowledgeService,
)


class EvidenceKnowledgeCompiler:

    VERSION = "1.0"

    MAX_SOURCES = 12
    MAX_ASSERTIONS = 128
    MAX_SOURCE_CHARS = 12000

    @staticmethod
    def digest(text):

        return hashlib.sha256(
            text.encode("utf-8")
        ).hexdigest()

    @staticmethod
    def text(value, name, limit=2000):

        if (
            not isinstance(value, str)
            or not value.strip()
            or len(value) > limit
        ):
            raise ValueError(
                "Invalid " + name
            )

        return value

    @staticmethod
    def matches(context, conditions):

        return all(
            field in context
            and type(context[field]) is type(value)
            and context[field] == value
            for field, value in conditions.items()
        )

    def construct(self, payload):

        if not isinstance(payload, dict):
            raise ValueError("Expected object")

        claim = self.text(
            payload.get("claim"), "claim"
        )

        domain = self.text(
            payload.get("domain"), "domain", 100
        )

        claim_id = self.text(
            payload.get("claim_id"), "claim_id", 100
        )

        attributes = payload.get("attributes")
        versions = payload.get("versions")
        sources = payload.get("sources")
        assertions = payload.get("assertions")

        if (
            not isinstance(attributes, dict)
            or not attributes
            or len(attributes) > 8
            or "outcome" in attributes
        ):
            raise ValueError("Invalid attributes")

        for field, values in attributes.items():

            self.text(field, "attribute", 100)

            if (
                not isinstance(values, list)
                or not values
                or len(values) > 256
                or any(
                    type(v) not in (str, int, bool)
                    for v in values
                )
                or len(set(values)) != len(values)
            ):
                raise ValueError(
                    "Invalid attribute values"
                )

        if prod(map(len, attributes.values())) > 256:
            raise ValueError("Context limit exceeded")

        if (
            not isinstance(versions, list)
            or not 1 <= len(versions) <= 8
        ):
            raise ValueError("Invalid temporal states")

        for version in versions:
            self.text(version, "version", 100)

        if len(set(versions)) != len(versions):
            raise ValueError("Duplicate temporal state")

        if (
            not isinstance(sources, list)
            or not 1 <= len(sources) <= self.MAX_SOURCES
        ):
            raise ValueError("Invalid source collection")

        documents = {}

        for source in sources:

            if not isinstance(source, dict):
                raise ValueError("Invalid source")

            source_id = self.text(
                source.get("source_id"),
                "source identifier",
                100,
            )

            if source_id in documents:
                raise ValueError("Duplicate source")

            text = self.text(
                source.get("text"),
                "source text",
                self.MAX_SOURCE_CHARS,
            )

            reference = self.text(
                source.get("reference"),
                "source reference",
            )

            documents[source_id] = {
                "source_id": source_id,
                "reference": reference,
                "text": text,
                "sha256": self.digest(text),
                "origin": "USER_SUPPLIED",
                "authentication": "NOT_ESTABLISHED",
            }

        if (
            not isinstance(assertions, list)
            or len(assertions) > self.MAX_ASSERTIONS
        ):
            raise ValueError("Invalid assertions")

        fields = sorted(attributes)

        contexts = [
            dict(zip(fields, values))
            for values in product(
                *(attributes[field] for field in fields)
            )
        ]

        checked = []
        rejected = []
        seen_ids = set()

        for item in assertions:

            if not isinstance(item, dict):
                raise ValueError("Invalid assertion")

            assertion_id = self.text(
                item.get("assertion_id"),
                "assertion identifier",
                100,
            )

            if assertion_id in seen_ids:
                raise ValueError("Duplicate assertion")

            seen_ids.add(assertion_id)

            version = item.get("version")
            conditions = item.get("conditions")
            outcome = item.get("outcome")
            source_id = item.get("source_id")
            quote = self.text(
                item.get("quote"),
                "evidence quotation",
            )

            if version not in versions:
                raise ValueError("Unknown version")

            if outcome not in (
                "SUPPORTED", "UNSUPPORTED"
            ):
                raise ValueError("Invalid assertion outcome")

            if (
                not isinstance(conditions, dict)
                or set(conditions) - set(attributes)
            ):
                raise ValueError("Invalid conditions")

            for field, value in conditions.items():

                if not any(
                    type(value) is type(allowed)
                    and value == allowed
                    for allowed in attributes[field]
                ):
                    raise ValueError(
                        "Invalid condition category"
                    )

            if (
                not isinstance(source_id, str)
                or source_id not in documents
            ):
                raise ValueError("Unknown source identifier")

            document = documents[source_id]

            if quote not in document["text"]:

                rejected.append({
                    "assertion_id": assertion_id,
                    "status": "QUOTE_NOT_FOUND",
                })

                continue

            checked.append({
                "assertion_id": assertion_id,
                "version": version,
                "conditions": conditions,
                "outcome": outcome,
                "source_id": source_id,
                "source_sha256": document["sha256"],
                "quote": quote,
                "quote_sha256": self.digest(quote),
                "quotation_fidelity": "PASS",
                "semantic_support": "NOT_ESTABLISHED",
            })

        tables = {}
        bindings = []
        distribution = {
            "SUPPORTED": 0,
            "UNSUPPORTED": 0,
            "UNKNOWN": 0,
            "CONFLICT": 0,
        }

        for version in versions:

            tables[version] = []

            for context in contexts:

                matching = [
                    item for item in checked
                    if item["version"] == version
                    and self.matches(
                        context,
                        item["conditions"],
                    )
                ]

                outcomes = {
                    item["outcome"]
                    for item in matching
                }

                if not outcomes:
                    outcome = "UNKNOWN"

                elif len(outcomes) > 1:
                    outcome = "CONFLICT"

                else:
                    outcome = next(iter(outcomes))

                distribution[outcome] += 1

                tables[version].append({
                    **context,
                    "outcome": outcome,
                })

                bindings.append({
                    "version": version,
                    "context": context,
                    "outcome": outcome,
                    "assertion_ids": [
                        item["assertion_id"]
                        for item in matching
                    ],
                    "semantic_verification":
                        "NOT_ESTABLISHED",
                })

        model = {
            "schema_version": "1.0",
            "domain": domain,
            "claim_id": claim_id,
            "claim": claim,
            "attributes": attributes,
            "admissible": contexts,
            "versions": tables,
            "sources": {
                source_id: document["reference"]
                for source_id, document
                in documents.items()
            },
            "evidence_manifest": {
                source_id: document["sha256"]
                for source_id, document
                in documents.items()
            },
            "assertion_evidence": checked,
            "row_evidence_bindings": bindings,
            "provenance":
                "COMPILED_FROM_PROPOSED_ASSERTIONS",
            "review_status":
                "INDEPENDENT_REVIEW_PENDING",
        }

        _, digest = UniversalKnowledgeService().compile(
            model
        )

        total = sum(distribution.values())

        covered = (
            distribution["SUPPORTED"]
            + distribution["UNSUPPORTED"]
        )

        return {
            "status": "MODEL_PROPOSAL_CONSTRUCTED",
            "compiler_version": self.VERSION,
            "model": model,
            "model_sha256": digest,
            "structural_validation": "PASS",
            "decision_row_count": total,
            "outcome_distribution": distribution,
            "assertion_coverage": covered / total,
            "accepted_assertion_count": len(checked),
            "rejected_assertions": rejected,
            "source_manifest": [
                {
                    "source_id": item["source_id"],
                    "reference": item["reference"],
                    "sha256": item["sha256"],
                    "origin": item["origin"],
                    "authentication":
                        item["authentication"],
                }
                for item in documents.values()
            ],
            "semantic_verification":
                "NOT_ESTABLISHED",
            "independent_review": "PENDING",
            "acceptance_authorized": False,
            "automatic_execution": False,
        }
