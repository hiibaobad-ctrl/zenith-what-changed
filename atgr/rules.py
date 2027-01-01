from enum import Enum
from dataclasses import dataclass
from datetime import date
from typing import Any


class Truth(str, Enum):
    TRUE = "TRUE"
    FALSE = "FALSE"
    UNKNOWN = "UNKNOWN"


@dataclass(frozen=True)
class Predicate:
    field: str
    operator: str
    value: Any

    def evaluate(self, facts):

        actual = facts.get(self.field)

        if actual is None:
            return Truth.UNKNOWN

        expected = self.value

        if self.operator == "eq":
            if type(actual) is not type(expected):
                return Truth.UNKNOWN
            result = actual == expected

        elif self.operator == "ne":
            if type(actual) is not type(expected):
                return Truth.UNKNOWN
            result = actual != expected

        elif self.operator == "in":
            result = actual in expected

        elif self.operator in ("gte", "lte"):
            if type(actual) not in (int, float):
                return Truth.UNKNOWN

            result = (
                actual >= expected
                if self.operator == "gte"
                else actual <= expected
            )

        else:
            raise ValueError(
                f"Unknown operator: {self.operator}"
            )

        return Truth.TRUE if result else Truth.FALSE


def conjunction(values):

    values = list(values)

    if Truth.FALSE in values:
        return Truth.FALSE

    if Truth.UNKNOWN in values:
        return Truth.UNKNOWN

    return Truth.TRUE


def disjunction(values):

    values = list(values)

    if Truth.TRUE in values:
        return Truth.TRUE

    if Truth.UNKNOWN in values:
        return Truth.UNKNOWN

    return Truth.FALSE


@dataclass(frozen=True)
class TemporalScope:

    start: str
    end: str

    def __post_init__(self):

        if date.fromisoformat(self.start) > date.fromisoformat(self.end):
            raise ValueError("Invalid temporal interval")

    def evaluate(self, value):

        if value is None:
            return Truth.UNKNOWN

        current = date.fromisoformat(value)

        valid = (
            date.fromisoformat(self.start)
            <= current
            <= date.fromisoformat(self.end)
        )

        return Truth.TRUE if valid else Truth.FALSE


@dataclass
class KnowledgeRule:

    rule_id: str
    domain: str
    conditions: list
    temporal_scope: TemporalScope
    conclusion: str
    hypothesis: str
    evidence: list
    provenance: dict

    def applicability(self, facts):

        checks = []

        for predicate in self.conditions:

            result = predicate.evaluate(facts)

            checks.append({
                "field": predicate.field,
                "operator": predicate.operator,
                "expected": predicate.value,
                "actual": facts.get(predicate.field),
                "status": result.value,
            })

        temporal = self.temporal_scope.evaluate(
            facts.get("application_date")
        )

        checks.append({
            "field": "application_date",
            "operator": "interval",
            "expected": {
                "start": self.temporal_scope.start,
                "end": self.temporal_scope.end,
            },
            "actual": facts.get("application_date"),
            "status": temporal.value,
        })

        status = conjunction(
            Truth(check["status"])
            for check in checks
        )

        return {
            "rule_id": self.rule_id,
            "domain": self.domain,
            "applicability": status.value,
            "conditions": checks,
            "missing_facts": sorted({
                check["field"]
                for check in checks
                if check["status"] == "UNKNOWN"
            }),
            "failed_conditions": [
                check
                for check in checks
                if check["status"] == "FALSE"
            ],
            "candidate_conclusion": (
                self.conclusion
                if status == Truth.TRUE
                else None
            ),
            "verification_status": "PENDING",
        }
