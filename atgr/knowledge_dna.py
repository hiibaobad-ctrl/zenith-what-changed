from collections import Counter
from math import log2


class KnowledgeDNA:

    VERSION = "1.0"

    @staticmethod
    def entropy(values):

        values = list(values)

        if not values:
            return None

        counts = Counter(values)
        total = len(values)

        return -sum(
            (count / total) * log2(count / total)
            for count in counts.values()
        )

    @classmethod
    def mutual_information(cls, left, right):

        if len(left) != len(right) or not left:
            raise ValueError(
                "Mutual information requires aligned observations"
            )

        return max(
            0.0,
            cls.entropy(left)
            + cls.entropy(right)
            - cls.entropy(zip(left, right))
        )

    @classmethod
    def information_gain(cls, rows, field):

        if not rows:
            return None

        groups = {}

        for row in rows:

            groups.setdefault(
                row[field], []
            ).append(row["outcome"])

        base = cls.entropy(
            row["outcome"] for row in rows
        )

        conditional = sum(
            len(values) / len(rows)
            * cls.entropy(values)
            for values in groups.values()
        )

        return max(
            0.0,
            base - conditional,
        )

    @staticmethod
    def context_key(row, attributes):

        return tuple(
            row[field]
            for field in attributes
        )

    @classmethod
    def aligned_rows(cls, before, after, attributes):

        left = {
            cls.context_key(row, attributes): row
            for row in before
        }

        right = {
            cls.context_key(row, attributes): row
            for row in after
        }

        if len(left) != len(before):
            raise ValueError("Duplicate earlier context")

        if len(right) != len(after):
            raise ValueError("Duplicate later context")

        if set(left) != set(right):
            raise ValueError(
                "Temporal universes are not aligned"
            )

        keys = sorted(left, key=repr)

        return [
            (left[key], right[key])
            for key in keys
        ]

    @staticmethod
    def compatible(rows, facts):

        observed = {
            field: value
            for field, value in facts.items()
            if value is not None
        }

        return [
            row
            for row in rows
            if all(
                field in row
                and type(row[field]) is type(value)
                and row[field] == value
                for field, value in observed.items()
            )
        ]

    @classmethod
    def summarize(cls, rows, attributes):

        counts = Counter(
            row["outcome"] for row in rows
        )

        return {
            "context_count": len(rows),
            "outcome_distribution": dict(
                sorted(counts.items())
            ),
            "decision_entropy": cls.entropy(
                row["outcome"] for row in rows
            ),
            "partition_count": len(counts),
            "attribute_information_gain": {
                field: cls.information_gain(
                    rows, field
                )
                for field in attributes
            },
        }

    @classmethod
    def measure(cls, before, after, attributes):

        pairs = cls.aligned_rows(
            before,
            after,
            attributes,
        )

        earlier = cls.summarize(before, attributes)
        later = cls.summarize(after, attributes)

        if not pairs:

            return {
                "status": "NO_COMPATIBLE_CONTEXTS",
                "before": earlier,
                "after": later,
                "decision_drift": None,
                "entropy_change": None,
                "partition_variation": None,
                "attribute_changes": {},
            }

        left = [
            old["outcome"]
            for old, new in pairs
        ]

        right = [
            new["outcome"]
            for old, new in pairs
        ]

        transitions = Counter(zip(left, right))

        changed = []

        for old, new in pairs:

            if old["outcome"] != new["outcome"]:

                changed.append({
                    "context": {
                        field: old[field]
                        for field in attributes
                    },
                    "before": old["outcome"],
                    "after": new["outcome"],
                })

        variation = max(
            0.0,
            cls.entropy(left)
            + cls.entropy(right)
            - 2 * cls.mutual_information(
                left, right
            )
        )

        attribute_changes = {}

        for field in attributes:

            old_gain = earlier[
                "attribute_information_gain"
            ][field]

            new_gain = later[
                "attribute_information_gain"
            ][field]

            change = new_gain - old_gain

            if old_gain <= 1e-12 and new_gain > 1e-12:
                direction = "EMERGED"

            elif old_gain > 1e-12 and new_gain <= 1e-12:
                direction = "DISAPPEARED"

            elif change > 1e-12:
                direction = "INCREASED"

            elif change < -1e-12:
                direction = "DECREASED"

            else:
                direction = "UNCHANGED"

            attribute_changes[field] = {
                "before_information_gain": old_gain,
                "after_information_gain": new_gain,
                "delta_information_gain": change,
                "marginal_relevance_transition":
                    direction,
            }

        return {
            "status": "MEASURED",
            "before": earlier,
            "after": later,
            "changed_context_count": len(changed),
            "unchanged_context_count":
                len(pairs) - len(changed),
            "decision_drift":
                len(changed) / len(pairs),
            "entropy_change":
                cls.entropy(right) - cls.entropy(left),
            "partition_variation": variation,
            "mutual_information":
                cls.mutual_information(left, right),
            "attribute_changes": attribute_changes,
            "outcome_transitions": [
                {
                    "before": old,
                    "after": new,
                    "count": count,
                }
                for (old, new), count
                in sorted(transitions.items())
            ],
            "changed_contexts": changed,
        }

    @classmethod
    def compare(cls, model, before_version,
                after_version, facts=None):

        attributes = sorted(model["attributes"])

        before = model["versions"][before_version]
        after = model["versions"][after_version]

        facts = {} if facts is None else facts

        global_change = cls.measure(
            before,
            after,
            attributes,
        )

        contextual_change = cls.measure(
            cls.compatible(before, facts),
            cls.compatible(after, facts),
            attributes,
        )

        return {
            "knowledge_dna_version": cls.VERSION,
            "domain": model["domain"],
            "claim_id": model["claim_id"],
            "before_version": before_version,
            "after_version": after_version,
            "global": global_change,
            "contextual": contextual_change,
            "weighting": "UNIFORM_MODELED_CONTEXTS",
            "entropy_unit": "bits",
            "evidence_evolution":
                "NOT_ESTABLISHED",
            "factual_verification":
                "NOT_ESTABLISHED",
            "acceptance_authorized": False,
            "scope_note": (
                "Marginal information gain is not "
                "equivalent to rough-set core membership "
                "or operational question elimination."
            ),
        }
