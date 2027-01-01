import json
from atgr.integrity import require_valid_text
from pathlib import Path

from atgr.rules import (
    Predicate,
    TemporalScope,
    KnowledgeRule,
)


class KnowledgeBase:

    OPERATORS = {
        "eq", "ne", "in", "gte", "lte"
    }

    def __init__(self, path):

        self.path = Path(path)

        data = json.loads(
            self.path.read_text(
                encoding="utf-8-sig"
            )
        )

        if data["schema_version"] != "1.0":
            raise ValueError(
                "Unsupported knowledge schema"
            )

        self.sources = data["sources"]
        self.rules = {}

        for raw in data["rules"]:

            rule = self.parse_rule(raw)

            if rule.rule_id in self.rules:
                raise ValueError(
                    f"Duplicate rule: {rule.rule_id}"
                )

            self.rules[rule.rule_id] = rule

        if not self.rules:
            raise ValueError("Empty knowledge base")

    def parse_rule(self, raw):

        for field in (
            "rule_id",
            "domain",
            "conclusion",
            "hypothesis",
        ):

            if not isinstance(raw[field], str):
                raise ValueError(
                    f"Invalid field: {field}"
                )

            if not raw[field].strip():
                raise ValueError(
                    f"Empty field: {field}"
                )

        require_valid_text(
            raw["hypothesis"],
            "rule hypothesis",
        )

        require_valid_text(
            raw["conclusion"],
            "rule conclusion",
        )

        conditions = []

        for item in raw["conditions"]:

            operator = item["operator"]
            value = item["value"]

            if operator not in self.OPERATORS:
                raise ValueError(
                    f"Invalid operator: {operator}"
                )

            if not isinstance(item["field"], str):
                raise ValueError("Invalid predicate field")

            if not item["field"].strip():
                raise ValueError("Empty predicate field")

            if value is None:
                raise ValueError("Null predicate target")

            if operator == "in":
                if not isinstance(value, list) or not value:
                    raise ValueError(
                        "Membership requires a nonempty list"
                    )

            if operator in ("gte", "lte"):
                if type(value) not in (int, float):
                    raise ValueError(
                        "Numeric comparison requires number"
                    )

            conditions.append(Predicate(**item))

        if not raw["evidence"]:
            raise ValueError(
                "Rule requires supporting evidence"
            )

        for excerpt in raw["evidence"]:

            if excerpt["source_id"] not in self.sources:
                raise ValueError(
                    "Unknown evidence source"
                )

            if not isinstance(excerpt["quote"], str):
                raise ValueError("Invalid quotation")

            if not excerpt["quote"].strip():
                raise ValueError("Empty quotation")

        for excerpt in raw["evidence"]:
            require_valid_text(
                excerpt["quote"],
                "evidence quotation",
            )

        return KnowledgeRule(
            rule_id=raw["rule_id"],
            domain=raw["domain"],
            conditions=conditions,
            temporal_scope=TemporalScope(
                **raw["temporal_scope"]
            ),
            conclusion=raw["conclusion"],
            hypothesis=raw["hypothesis"],
            evidence=raw["evidence"],
            provenance=raw["provenance"],
        )

    def evaluate(self, facts, domain=None):

        return [
            rule.applicability(facts)
            for rule in self.rules.values()
            if domain is None or rule.domain == domain
        ]

