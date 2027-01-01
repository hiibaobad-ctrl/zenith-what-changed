from collections import defaultdict
from math import log2


UNRESOLVED = {
    None,
    "unverified",
    "conflicting evidence",
    "UNKNOWN",
    "UNVERIFIED",
    "CONFLICT",
}


def entropy(values):

    values = list(values)

    if not values:
        return 0.0

    counts = defaultdict(int)

    for value in values:
        counts[value] += 1

    total = len(values)

    return -sum(
        (count / total) * log2(count / total)
        for count in counts.values()
    )


class DecisionGranulator:

    def partition(self, scenarios, fields):

        groups = defaultdict(list)

        for scenario in scenarios:

            key = tuple(
                scenario.get(field)
                for field in fields
            )

            groups[key].append(scenario)

        return dict(groups)

    def inspect(self, scenarios):

        outcomes = {
            scenario.get("outcome")
            for scenario in scenarios
        }

        unresolved = any(
            value in UNRESOLVED
            for value in outcomes
        )

        known = {
            value
            for value in outcomes
            if value not in UNRESOLVED
        }

        preserving = (
            bool(scenarios)
            and len(known) == 1
            and not unresolved
        )

        return {
            "size": len(scenarios),
            "known_outcomes": sorted(known),
            "unresolved": unresolved,
            "decision_preserving": preserving,
            "entropy": entropy(
                scenario.get("outcome")
                for scenario in scenarios
            ),
        }

    def information_gain(
        self,
        scenarios,
        field,
    ):

        if not scenarios:
            return 0.0

        initial = self.inspect(
            scenarios
        )["entropy"]

        groups = self.partition(
            scenarios,
            [field],
        )

        remaining = sum(
            len(group) / len(scenarios)
            * self.inspect(group)["entropy"]
            for group in groups.values()
        )

        return max(
            0.0,
            initial - remaining,
        )

    def refine(
        self,
        scenarios,
        candidate_fields,
    ):

        scenarios = list(scenarios)

        inspection = self.inspect(
            scenarios
        )

        if inspection["decision_preserving"]:

            return {
                "status": "DECISION_PRESERVING",
                "inspection": inspection,
                "refinement_field": None,
            }

        scores = {
            field: self.information_gain(
                scenarios,
                field,
            )
            for field in candidate_fields
        }

        interaction_fallback = False

        if (
            scores
            and max(scores.values()) <= 1e-12
            and len(inspection["known_outcomes"]) > 1
        ):

            splittable = {
                field: len(self.partition(scenarios, [field]))
                for field in candidate_fields
                if len(self.partition(scenarios, [field])) > 1
            }

            if splittable:

                selected = max(
                    sorted(splittable),
                    key=splittable.get,
                )

                groups = self.partition(
                    scenarios, [selected]
                )

                return {
                    "status": "REFINEMENT_REQUIRED",
                    "inspection": inspection,
                    "information_gain": scores,
                    "refinement_field": selected,
                    "selection_method": "ATTRIBUTE_INTERACTION_FALLBACK",
                    "granules": [
                        {
                            "value": key[0],
                            **self.inspect(group),
                        }
                        for key, group in groups.items()
                    ],
                }

        if not scores or max(scores.values()) <= 1e-12:

            return {
                "status": "UNRESOLVED",
                "inspection": inspection,
                "information_gain": scores,
                "refinement_field": None,
            }

        best = max(
            sorted(scores),
            key=scores.get,
        )

        groups = self.partition(
            scenarios,
            [best],
        )

        return {
            "status": "REFINEMENT_REQUIRED",
            "inspection": inspection,
            "information_gain": scores,
            "refinement_field": best,
            "granules": [
                {
                    "value": key[0],
                    **self.inspect(group),
                }
                for key, group in groups.items()
            ],
        }


if __name__ == "__main__":

    import json

    # Synthetic diagnostic example.
    # Not a real policy classification.

    scenarios = [
        {
            "has_record": True,
            "record_count": 1,
            "outcome": "CLASS_A",
        },
        {
            "has_record": True,
            "record_count": 2,
            "outcome": "CLASS_B",
        },
        {
            "has_record": True,
            "record_count": 3,
            "outcome": "CLASS_B",
        },
    ]

    engine = DecisionGranulator()

    print(json.dumps(
        engine.refine(
            scenarios,
            ["has_record", "record_count"],
        ),
        indent=2,
    ))
