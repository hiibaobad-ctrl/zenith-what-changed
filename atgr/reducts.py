from collections import defaultdict
from itertools import combinations


UNKNOWN = {
    None,
    "UNKNOWN",
    "UNVERIFIED",
    "CONFLICT",
    "unverified",
    "conflicting evidence",
}


class RoughSetReductEngine:

    def positive_region(
        self,
        rows,
        attributes,
        decision="outcome",
    ):

        rows = list(rows)
        groups = defaultdict(list)

        for index, row in enumerate(rows):

            key = tuple(
                row[a] for a in attributes
            )

            groups[key].append(index)

        positive = set()

        for indexes in groups.values():

            outcomes = {
                rows[i][decision]
                for i in indexes
            }

            known = not any(
                value in UNKNOWN
                for value in outcomes
            )

            if known and len(outcomes) == 1:
                positive.update(indexes)

        return positive

    def dependency(
        self,
        rows,
        attributes,
        decision="outcome",
    ):

        rows = list(rows)

        if not rows:
            return 0.0

        return len(
            self.positive_region(
                rows,
                attributes,
                decision,
            )
        ) / len(rows)

    def reducts(
        self,
        rows,
        attributes,
        decision="outcome",
    ):

        rows = list(rows)
        attributes = sorted(set(attributes))

        if not rows:
            raise ValueError(
                "Empty decision table"
            )

        if len(attributes) > 15:
            raise ValueError(
                "Exact search limited to 15 attributes"
            )

        for row in rows:

            if decision not in row:
                raise ValueError(
                    "Missing decision"
                )

            for attribute in attributes:

                if attribute not in row:
                    raise ValueError(
                        f"Missing attribute: {attribute}"
                    )

                if row[attribute] is None:
                    raise ValueError(
                        f"Incomplete attribute: {attribute}"
                    )

        target = self.positive_region(
            rows,
            attributes,
            decision,
        )

        found = []

        for size in range(len(attributes) + 1):

            for subset in combinations(
                attributes, size
            ):

                candidate = set(subset)

                if any(
                    set(previous).issubset(candidate)
                    for previous in found
                ):
                    continue

                region = self.positive_region(
                    rows,
                    subset,
                    decision,
                )

                if region == target:
                    found.append(list(subset))

        core = (
            set.intersection(
                *(set(r) for r in found)
            )
            if found else set()
        )

        unresolved = sum(
            row[decision] in UNKNOWN
            for row in rows
        )

        return {
            "universe_size": len(rows),
            "attributes": attributes,
            "dependency_degree":
                len(target) / len(rows),
            "positive_region_size": len(target),
            "reducts": found,
            "core": sorted(core),
            "unresolved_decisions": unresolved,
            "decision_complete":
                len(target) == len(rows),
        }

    def compare(
        self,
        old_rows,
        new_rows,
        attributes,
    ):

        old_rows = list(old_rows)
        new_rows = list(new_rows)

        attributes = sorted(set(attributes))

        def context_keys(rows):

            keys = [
                tuple(row[a] for a in attributes)
                for row in rows
            ]

            if len(keys) != len(set(keys)):
                raise ValueError(
                    "Duplicate context"
                )

            return set(keys)

        if context_keys(old_rows) != context_keys(new_rows):
            raise ValueError(
                "Temporal comparison requires "
                "the same context universe"
            )

        old = self.reducts(
            old_rows,
            attributes,
        )

        new = self.reducts(
            new_rows,
            attributes,
        )

        old_core = set(old["core"])
        new_core = set(new["core"])

        old_relevant = {
            a
            for reduct in old["reducts"]
            for a in reduct
        }

        new_relevant = {
            a
            for reduct in new["reducts"]
            for a in reduct
        }

        return {
            "old": old,
            "new": new,
            "lost_core_attributes":
                sorted(old_core - new_core),
            "gained_core_attributes":
                sorted(new_core - old_core),
            "lost_reduct_relevance":
                sorted(old_relevant - new_relevant),
            "gained_reduct_relevance":
                sorted(new_relevant - old_relevant),
            "core_symmetric_difference":
                sorted(old_core ^ new_core),
            "safe_for_question_elimination":
                old["decision_complete"]
                and new["decision_complete"],
        }
