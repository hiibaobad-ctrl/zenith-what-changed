import json
from datetime import date, timedelta

from atgr.temporal import TemporalEngine


UNSUPPORTED = {
    "unverified",
    "conflicting evidence",
}


class CounterfactualEngine:

    def __init__(self, evidence_path):
        self.temporal = TemporalEngine(evidence_path)

    @staticmethod
    def supported(scenario):
        return (
            scenario["outcome"] not in UNSUPPORTED
            and bool(scenario["evidence"])
        )

    @staticmethod
    def signature(scenario):
        return (
            scenario["outcome"],
            tuple(sorted(scenario["matched_rules"])),
        )

    def temporal_granules(self, loan_type):
        if loan_type not in self.temporal.loan_types:
            raise ValueError("Unsupported loan type")

        scenarios = self.temporal.build_granule(
            loan_type=loan_type
        )

        granules = []

        for scenario in scenarios:
            day = scenario["application_date"]
            signature = self.signature(scenario)

            if (
                granules
                and granules[-1]["signature"] == signature
            ):
                granules[-1]["end"] = day
                granules[-1]["days"] += 1

            else:
                granules.append({
                    "granule_id": (
                        f"G{len(granules) + 1:03d}"
                    ),
                    "start": day,
                    "end": day,
                    "days": 1,
                    "loan_type": loan_type,
                    "outcome": scenario["outcome"],
                    "signature": signature,
                    "matched_rules": (
                        scenario["matched_rules"]
                    ),
                    "evidence": scenario["evidence"],
                    "evidence_supported": (
                        self.supported(scenario)
                    ),
                })

        original_size = len(scenarios)

        compression = (
            1 - len(granules) / original_size
            if original_size else 0
        )

        return {
            "loan_type": loan_type,
            "original_size": original_size,
            "granule_count": len(granules),
            "compression": round(compression, 6),
            "granules": granules,
        }

    def transitions(self, loan_type):
        granules = self.temporal_granules(
            loan_type
        )["granules"]

        changes = []

        for before, after in zip(
            granules, granules[1:]
        ):
            if before["outcome"] == after["outcome"]:
                continue

            supported_change = (
                before["evidence_supported"]
                and after["evidence_supported"]
            )

            changes.append({
                "transition_date": after["start"],
                "loan_type": loan_type,
                "before": before["outcome"],
                "after": after["outcome"],
                "status": (
                    "EVIDENCE_LINKED_CHANGE"
                    if supported_change
                    else "EVIDENCE_BOUNDARY"
                ),
                "before_rules": before["matched_rules"],
                "after_rules": after["matched_rules"],
                "before_evidence": before["evidence"],
                "after_evidence": after["evidence"],
            })

        return changes

    def distance(self, original, candidate):
        original_date = date.fromisoformat(
            original["application_date"]
        )

        candidate_date = date.fromisoformat(
            candidate["application_date"]
        )

        day_distance = abs(
            (candidate_date - original_date).days
        )

        loan_changed = int(
            original["loan_type"]
            != candidate["loan_type"]
        )

        changed_fields = (
            int(day_distance > 0) + loan_changed
        )

        return (
            changed_fields,
            day_distance,
            loan_changed,
        )

    def explain_changes(self, original, candidate):
        changes = {}

        for field in (
            "application_date",
            "loan_type",
        ):
            if original[field] != candidate[field]:
                changes[field] = {
                    "from": original[field],
                    "to": candidate[field],
                }

        return changes

    def find_counterfactuals(
        self,
        application_date,
        loan_type,
        limit=5,
        forward_only=False,
        mutable_fields=(
            "application_date",
            "loan_type",
        ),
    ):
        if limit < 1:
            raise ValueError("Limit must be positive")

        original = self.temporal.evaluate(
            application_date,
            loan_type,
        )

        if not self.supported(original):
            return {
                "status": "ABSTAIN",
                "reason": (
                    "Original conclusion lacks "
                    "encoded evidence support"
                ),
                "original": original,
                "counterfactuals": [],
            }

        candidates = []

        for scenario in self.temporal.build_granule():

            if not self.supported(scenario):
                continue

            if scenario["outcome"] == original["outcome"]:
                continue

            if (
                forward_only
                and scenario["application_date"]
                < application_date
            ):
                continue

            changes = self.explain_changes(
                original, scenario
            )

            if not set(changes).issubset(
                mutable_fields
            ):
                continue

            distance = self.distance(
                original, scenario
            )

            candidates.append({
                "changed_fields": distance[0],
                "day_distance": distance[1],
                "loan_changed": distance[2],
                "changes": changes,
                "outcome": scenario["outcome"],
                "application_date": (
                    scenario["application_date"]
                ),
                "loan_type": scenario["loan_type"],
                "matched_rules": (
                    scenario["matched_rules"]
                ),
                "evidence": scenario["evidence"],
                "verification_status": (
                    "ENCODED_EVIDENCE_ONLY"
                ),
            })

        candidates.sort(
            key=lambda item: (
                item["changed_fields"],
                item["day_distance"],
                item["loan_changed"],
                item["application_date"],
                item["loan_type"],
            )
        )

        if not candidates:
            return {
                "status": "NO_SUPPORTED_COUNTERFACTUAL",
                "original": original,
                "counterfactuals": [],
            }

        return {
            "status": "FOUND",
            "original": original,
            "minimal": candidates[0],
            "counterfactuals": candidates[:limit],
        }


if __name__ == "__main__":

    engine = CounterfactualEngine(
        "beijing_evidence.json"
    )

    print("\n=== SEMANTIC GRANULATION ===")

    print(json.dumps(
        engine.temporal_granules("provident_fund"),
        ensure_ascii=False,
        indent=2,
    ))

    print("\n=== POLICY TRANSITIONS ===")

    print(json.dumps(
        engine.transitions("provident_fund"),
        ensure_ascii=False,
        indent=2,
    ))

    print("\n=== MINIMAL COUNTERFACTUAL ===")

    print(json.dumps(
        engine.find_counterfactuals(
            "2023-10-31",
            "provident_fund",
            forward_only=True,
            mutable_fields=("application_date",),
        ),
        ensure_ascii=False,
        indent=2,
    ))
