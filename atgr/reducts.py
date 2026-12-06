from collections import defaultdict
from itertools import combinations
from collections.abc import Mapping


UNKNOWN_MARKERS = {
    "unknown",
    "unverified",
    "conflict",
    "conflicting evidence",
}


class RoughSetReductEngine:
    """Exact rough-set reduct analysis.

    Mathematical results are diagnostic only.
    This class never authorizes operational question elimination.
    """

    @staticmethod
    def _is_unknown(value):
        if value is None:
            return True

        if isinstance(value, str):
            return value.strip().casefold() in UNKNOWN_MARKERS

        return False

    @staticmethod
    def _prepare(rows, attributes, decision="outcome"):

        if not isinstance(decision, str) or not decision.strip():
            raise ValueError("Invalid decision attribute")

        if isinstance(attributes, str):
            raise ValueError("Attributes must be a collection")

        try:
            rows = list(rows)
            attributes = sorted(set(attributes))
        except (TypeError, ValueError):
            raise ValueError("Invalid rows or attributes")

        if any(
            not isinstance(a, str) or not a.strip()
            for a in attributes
        ):
            raise ValueError("Invalid condition attribute")

        if decision in attributes:
            raise ValueError(
                "Decision attribute cannot be a condition attribute"
            )

        for index, row in enumerate(rows):

            if not isinstance(row, Mapping):
                raise ValueError(
                    f"Row {index} must be a mapping"
                )

            if decision not in row:
                raise ValueError(
                    f"Row {index} is missing decision"
                )

            values = [row[decision]]

            for attribute in attributes:

                if attribute not in row:
                    raise ValueError(
                        f"Row {index} missing attribute: {attribute}"
                    )

                values.append(row[attribute])

            for value in values:
                try:
                    hash(value)
                except TypeError:
                    raise ValueError(
                        f"Row {index} contains a non-hashable value"
                    )

        return rows, attributes

    @staticmethod
    def _positive_region(rows, attributes, decision):

        groups = defaultdict(list)

        for index, row in enumerate(rows):
            key = tuple(row[a] for a in attributes)
            groups[key].append(index)

        positive = set()

        for indexes in groups.values():

            outcomes = {
                rows[i][decision]
                for i in indexes
            }

            known = not any(
                RoughSetReductEngine._is_unknown(value)
                for value in outcomes
            )

            if known and len(outcomes) == 1:
                positive.update(indexes)

        return positive

    def positive_region(
        self,
        rows,
        attributes,
        decision="outcome",
    ):

        rows, attributes = self._prepare(
            rows, attributes, decision
        )

        return self._positive_region(
            rows, attributes, decision
        )

    def dependency(
        self,
        rows,
        attributes,
        decision="outcome",
    ):

        rows, attributes = self._prepare(
            rows, attributes, decision
        )

        if not rows:
            return 0.0

        positive = self._positive_region(
            rows, attributes, decision
        )

        return len(positive) / len(rows)

    def _reducts_prepared(
        self,
        rows,
        attributes,
        decision,
    ):

        if not rows:
            raise ValueError("Empty decision table")

        if len(attributes) > 15:
            raise ValueError(
                "Exact search limited to 15 attributes"
            )

        target = self._positive_region(
            rows, attributes, decision
        )

        found = []

        for size in range(len(attributes) + 1):

            for subset in combinations(attributes, size):

                candidate = set(subset)

                if any(
                    set(previous).issubset(candidate)
                    for previous in found
                ):
                    continue

                region = self._positive_region(
                    rows, subset, decision
                )

                if region == target:
                    found.append(list(subset))

        core = (
            set.intersection(
                *(set(reduct) for reduct in found)
            )
            if found else set()
        )

        unknown_rows = sum(
            self._is_unknown(row[decision])
            for row in rows
        )

        groups = defaultdict(list)

        for index, row in enumerate(rows):
            key = tuple(row[a] for a in attributes)
            groups[key].append(index)

        inconsistent_rows = 0

        for indexes in groups.values():

            outcomes = {
                rows[i][decision]
                for i in indexes
            }

            if (
                len(outcomes) > 1
                and not any(
                    self._is_unknown(value)
                    for value in outcomes
                )
            ):
                inconsistent_rows += len(indexes)

        complete = (
            len(target) == len(rows)
            and unknown_rows == 0
            and inconsistent_rows == 0
        )

        informative = (
            bool(target)
            and found != [[]]
        )

        return {
            "universe_size": len(rows),
            "attributes": attributes,
            "dependency_degree": len(target) / len(rows),
            "positive_region_size": len(target),
            "boundary_region_size": len(rows) - len(target),
            "reducts": found,
            "core": sorted(core),
            "unknown_decisions": unknown_rows,
            "inconsistent_rows": inconsistent_rows,
            "decision_complete": complete,
            "positive_region_nonempty": bool(target),
            "reducts_informative": informative,
            "mathematical_analysis_only": True,
            "operational_authorization": False,
        }

    def reducts(
        self,
        rows,
        attributes,
        decision="outcome",
    ):

        rows, attributes = self._prepare(
            rows, attributes, decision
        )

        return self._reducts_prepared(
            rows, attributes, decision
        )

    def compare(
        self,
        old_rows,
        new_rows,
        attributes,
        decision="outcome",
    ):

        old_rows, attributes = self._prepare(
            old_rows, attributes, decision
        )

        new_rows, new_attributes = self._prepare(
            new_rows, attributes, decision
        )

        if not old_rows or not new_rows:
            raise ValueError(
                "Temporal comparison requires non-empty tables"
            )

        if attributes != new_attributes:
            raise ValueError("Attribute schema mismatch")

        def context_keys(rows):

            keys = [
                tuple(row[a] for a in attributes)
                for row in rows
            ]

            if len(keys) != len(set(keys)):
                raise ValueError("Duplicate context")

            return set(keys)

        old_keys = context_keys(old_rows)
        new_keys = context_keys(new_rows)

        if old_keys != new_keys:
            raise ValueError(
                "Temporal comparison requires "
                "the same context universe"
            )

        old = self._reducts_prepared(
            old_rows, attributes, decision
        )

        new = self._reducts_prepared(
            new_rows, attributes, decision
        )

        old_core = set(old["core"])
        new_core = set(new["core"])

        old_relevant = {
            attribute
            for reduct in old["reducts"]
            for attribute in reduct
        }

        new_relevant = {
            attribute
            for reduct in new["reducts"]
            for attribute in reduct
        }

        complete = (
            old["decision_complete"]
            and new["decision_complete"]
        )

        return {
            "old": old,
            "new": new,
            "same_context_universe": True,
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
            "mathematical_comparison_complete": complete,
            "mathematical_preservation_assessed": True,
            "safe_for_question_elimination": False,
            "operational_authorization": False,
            "authorization_reason":
                "REQUIRES_AUTHENTICATED_INDEPENDENT_REVIEW_AND_SCOPE_BINDING",
        }
