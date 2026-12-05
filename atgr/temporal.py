import json
from datetime import date, timedelta
from pathlib import Path
from collections import Counter
from atgr.engine import entropy


UNKNOWN = "unverified"
CONFLICT = "conflicting evidence"


class TemporalEngine:

    def __init__(self, evidence_path):
        data = json.loads(
            Path(evidence_path).read_text(
                encoding="utf-8-sig"
            )
        )

        self.sources = data["sources"]

        records = {
            (r["application_date"], r["loan_type"]): r
            for r in data["results"]
        }

        self.start = date(2023, 9, 15)
        self.end = date(2023, 11, 2)

        self.loan_types = (
            "commercial",
            "provident_fund",
        )

        self.rules = [
            {
                "id": "R001",
                "loan_type": "commercial",
                "start": date(2023, 9, 15),
                "end": date(2023, 9, 15),
                "record": records[
                    ("2023-09-15", "commercial")
                ],
            },
            {
                "id": "R002",
                "loan_type": "provident_fund",
                "start": date(2023, 9, 15),
                "end": date(2023, 10, 31),
                "record": records[
                    ("2023-09-15", "provident_fund")
                ],
            },
            {
                "id": "R003",
                "loan_type": "provident_fund",
                "start": date(2023, 11, 1),
                "end": date(2023, 11, 2),
                "record": records[
                    ("2023-11-02", "provident_fund")
                ],
            },
        ]

    def evaluate(self, application_date, loan_type):
        if isinstance(application_date, str):
            application_date = date.fromisoformat(
                application_date
            )

        matching = [
            rule for rule in self.rules
            if rule["loan_type"] == loan_type
            and rule["start"] <= application_date <= rule["end"]
        ]

        outcomes = {
            rule["record"]["classification"]
            for rule in matching
        }

        if not outcomes:
            outcome = UNKNOWN
        elif len(outcomes) > 1:
            outcome = CONFLICT
        else:
            outcome = next(iter(outcomes))

        evidence = []

        for rule in matching:
            for excerpt in rule["record"]["evidence"]:
                source = self.sources[
                    excerpt["source_id"]
                ]

                evidence.append({
                    "rule_id": rule["id"],
                    "source_id": excerpt["source_id"],
                    "title": source["title"],
                    "url": source["url"],
                    "quote": excerpt["quote"],
                })

        return {
            "application_date": application_date.isoformat(),
            "loan_type": loan_type,
            "outcome": outcome,
            "matched_rules": [
                rule["id"] for rule in matching
            ],
            "evidence": evidence,
        }

    def build_granule(
        self,
        application_date=None,
        loan_type=None,
    ):
        if application_date is not None:
            days = [
                date.fromisoformat(application_date)
            ]
        else:
            days = [
                self.start + timedelta(days=i)
                for i in range(
                    (self.end - self.start).days + 1
                )
            ]

        loans = (
            [loan_type]
            if loan_type is not None
            else self.loan_types
        )

        return [
            self.evaluate(day, loan)
            for day in days
            for loan in loans
        ]

    def approximations(self, granule):
        labels = {
            "first-home treatment",
            "second-home treatment",
        }

        outcomes = [
            item["outcome"] for item in granule
        ]

        unresolved = any(
            outcome in (UNKNOWN, CONFLICT)
            for outcome in outcomes
        )

        definite = []

        if outcomes and len(set(outcomes)) == 1:
            if outcomes[0] in labels:
                definite = [outcomes[0]]

        supported_possible = sorted(
            set(outcomes) & labels
        )

        conservative_possible = (
            sorted(labels)
            if unresolved
            else supported_possible
        )

        return {
            "lower": definite,
            "upper_supported": supported_possible,
            "upper_conservative": conservative_possible,
            "boundary": sorted(
                set(conservative_possible)
                - set(definite)
            ),
            "unresolved_evidence": unresolved,
        }

    def information_gain(self, granule, field):
        if not granule:
            return 0.0

        initial = entropy([
            item["outcome"] for item in granule
        ])

        partitions = {}

        for item in granule:
            partitions.setdefault(
                item[field], []
            ).append(item)

        remaining = sum(
            len(group) / len(granule)
            * entropy([
                item["outcome"] for item in group
            ])
            for group in partitions.values()
        )

        return max(0.0, initial - remaining)

    def reason(
        self,
        application_date=None,
        loan_type=None,
    ):
        granule = self.build_granule(
            application_date,
            loan_type,
        )

        outcomes = [
            item["outcome"] for item in granule
        ]

        approximation = self.approximations(granule)

        scores = {}

        if application_date is None:
            scores["application_date"] = round(
                self.information_gain(
                    granule,
                    "application_date"
                ), 6
            )

        if loan_type is None:
            scores["loan_type"] = round(
                self.information_gain(
                    granule,
                    "loan_type"
                ), 6
            )

        supported = [
            item for item in granule
            if item["outcome"] not in (
                UNKNOWN, CONFLICT
            )
        ]

        result = {
            "granule_size": len(granule),
            "outcome_counts": dict(Counter(outcomes)),
            "entropy": round(entropy(outcomes), 6),
            "coverage": round(
                len(supported) / len(granule), 6
            ) if granule else 0.0,
            "approximations": approximation,
            "information_gain": scores,
        }

        if approximation["lower"]:
            result["status"] = "RESOLVED"
            result["classification"] = (
                approximation["lower"][0]
            )

        elif set(outcomes) == {CONFLICT}:
            result["status"] = "CONFLICT"

        elif scores and max(scores.values()) > 0:
            result["status"] = "ASK"
            result["question_field"] = max(
                scores,
                key=scores.get
            )

        else:
            result["status"] = "ABSTAIN"

        evidence = {}

        for item in granule:
            for excerpt in item["evidence"]:
                key = (
                    excerpt["rule_id"],
                    excerpt["source_id"],
                    excerpt["quote"],
                )
                evidence[key] = excerpt

        result["evidence"] = list(evidence.values())

        return result


if __name__ == "__main__":
    engine = TemporalEngine("beijing_evidence.json")

    cases = [
        {"application_date": "2023-10-15",
         "loan_type": "provident_fund"},

        {"application_date": "2023-10-31",
         "loan_type": "provident_fund"},

        {"application_date": "2023-11-01",
         "loan_type": "provident_fund"},

        {"application_date": "2023-12-15",
         "loan_type": "provident_fund"},

        {"loan_type": "provident_fund"},

        {},
    ]

    for facts in cases:
        print("\nFACTS:", facts)
        print(json.dumps(
            engine.reason(**facts),
            ensure_ascii=False,
            indent=2,
        ))
