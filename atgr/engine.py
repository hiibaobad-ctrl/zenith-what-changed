import itertools
import json
import math
from collections import Counter
from pathlib import Path


UNKNOWN = "unverified"

FIELDS = {
    "application_date": (
        "2023-09-15",
        "2023-11-02",
    ),
    "loan_type": (
        "commercial",
        "provident_fund",
    ),
}

QUESTIONS = {
    "application_date": "您的贷款申请日期是什么时候？",
    "loan_type": "您申请的是商业贷款还是住房公积金贷款？",
}


def entropy(outcomes):
    if not outcomes:
        return 0.0

    counts = Counter(outcomes)
    total = len(outcomes)

    return -sum(
        (n / total) * math.log2(n / total)
        for n in counts.values()
    )


class ATGREngine:

    def __init__(self, evidence_path):
        data = json.loads(
            Path(evidence_path).read_text(
                encoding="utf-8-sig"
            )
        )

        self.sources = data["sources"]
        self.records = {}

        for record in data["results"]:
            key = (
                record["application_date"],
                record["loan_type"],
            )

            self.records.setdefault(key, []).append(record)

        self.universe = self.build_universe()

    def build_universe(self):
        scenarios = []

        for date, loan in itertools.product(
            FIELDS["application_date"],
            FIELDS["loan_type"],
        ):
            records = self.records.get((date, loan), [])

            outcomes = {
                record["classification"]
                for record in records
            }

            if not outcomes:
                outcome = UNKNOWN
            elif len(outcomes) > 1:
                outcome = "conflicting evidence"
            else:
                outcome = next(iter(outcomes))

            scenarios.append({
                "application_date": date,
                "loan_type": loan,
                "outcome": outcome,
                "records": records,
            })

        return scenarios

    def refine(self, facts):
        return [
            scenario
            for scenario in self.universe
            if all(
                value is None or
                scenario.get(field) == value
                for field, value in facts.items()
            )
        ]

    def information_gain(self, granule, field):
        if not granule:
            return 0.0

        initial = entropy([
            scenario["outcome"]
            for scenario in granule
        ])

        partitions = {}

        for scenario in granule:
            value = scenario[field]
            partitions.setdefault(value, []).append(scenario)

        remaining = sum(
            len(group) / len(granule) *
            entropy([item["outcome"] for item in group])
            for group in partitions.values()
        )

        return max(0.0, initial - remaining)

    def reason(self, facts):
        for field in facts:
            if field not in FIELDS:
                raise ValueError(
                    f"Unknown field: {field}"
                )

        granule = self.refine(facts)

        if not granule:
            return {
                "status": "ABSTAIN",
                "reason": "Outside verified domain",
            }

        outcomes = [
            scenario["outcome"]
            for scenario in granule
        ]

        unique = set(outcomes)

        missing = [
            field for field in FIELDS
            if facts.get(field) is None
        ]

        scores = {
            field: round(
                self.information_gain(granule, field), 6
            )
            for field in missing
        }

        result = {
            "entropy": round(entropy(outcomes), 6),
            "granule_size": len(granule),
            "outcome_counts": dict(Counter(outcomes)),
            "information_gain": scores,
            "coverage": round(
                sum(
                    item["outcome"] not in (
                        UNKNOWN, "conflicting evidence"
                    )
                    for item in granule
                ) / len(granule), 6
            ),
        }

        if unique == {UNKNOWN}:
            result.update({
                "status": "ABSTAIN",
                "reason": "No supporting evidence",
            })

        elif len(unique) == 1 and UNKNOWN not in unique:
            outcome = next(iter(unique))

            if outcome == "conflicting evidence":
                result.update({
                    "status": "CONFLICT",
                })
            else:
                evidence = []

                for item in granule:
                    for record in item["records"]:
                        for excerpt in record["evidence"]:
                            source = self.sources[
                                excerpt["source_id"]
                            ]

                            evidence.append({
                                "source_id": excerpt["source_id"],
                                "title": source["title"],
                                "url": source["url"],
                                "quote": excerpt["quote"],
                            })

                result.update({
                    "status": "RESOLVED",
                    "classification": outcome,
                    "evidence": evidence,
                })

        elif scores and max(scores.values()) > 0:
            field = max(scores, key=scores.get)

            result.update({
                "status": "ASK",
                "question_field": field,
                "question": QUESTIONS[field],
            })

        else:
            result.update({
                "status": "ABSTAIN",
                "reason": "Insufficient discriminating evidence",
            })

        return result


if __name__ == "__main__":
    engine = ATGREngine("beijing_evidence.json")

    cases = [
        {},
        {"application_date": "2023-09-15"},
        {"loan_type": "provident_fund"},
        {
            "application_date": "2023-11-02",
            "loan_type": "provident_fund",
        },
        {
            "application_date": "2023-11-02",
            "loan_type": "commercial",
        },
    ]

    for facts in cases:
        print("\nFACTS:", facts)
        print(json.dumps(
            engine.reason(facts),
            ensure_ascii=False,
            indent=2,
        ))
