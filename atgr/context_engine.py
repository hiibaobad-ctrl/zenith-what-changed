from copy import deepcopy
from itertools import product

from atgr.decision_granules import DecisionGranulator
from atgr.reducts import RoughSetReductEngine


class ContextDecisionEngine:

    def __init__(self, attributes, versions, admissible=None):

        self.admissible = deepcopy(admissible)

        self.attributes = deepcopy(attributes)
        self.versions = deepcopy(versions)

        self.granulator = DecisionGranulator()
        self.reduct_engine = RoughSetReductEngine()

        if not self.attributes:
            raise ValueError("No contextual attributes")

        if not self.versions:
            raise ValueError("No knowledge versions")

        self.validate()


    @staticmethod
    def strict_equal(left, right):

        return (
            type(left) is type(right)
            and left == right
        )


    def valid_value(self, field, value):

        return any(
            self.strict_equal(value, allowed)
            for allowed in self.attributes[field]
        )


    def context_key(self, row):

        return tuple(
            row[field]
            for field in self.attributes
        )


    def validate(self):

        for field, values in self.attributes.items():

            if not isinstance(values, list) or not values:
                raise ValueError(
                    f"Invalid attribute domain: {field}"
                )

            if any(
                type(value) not in (str, int, bool)
                for value in values
            ):
                raise ValueError(
                    f"Unsupported category: {field}"
                )

            if len(set(values)) != len(values):
                raise ValueError(
                    f"Duplicate category: {field}"
                )

        universe_size = 1

        for values in self.attributes.values():
            universe_size *= len(values)

        if universe_size > 100000:

            raise ValueError(
                "Modeled universe exceeds limit"
            )

        full_universe = set(
            product(*self.attributes.values())
        )

        if self.admissible is None:
            expected = full_universe
        else:
            expected = set()

            for context in self.admissible:

                if set(context) != set(self.attributes):
                    raise ValueError(
                        "Incomplete admissible context"
                    )

                for field, value in context.items():

                    if not self.valid_value(field, value):
                        raise ValueError(
                            "Invalid admissible category"
                        )

                key = self.context_key(context)

                if key in expected:
                    raise ValueError(
                        "Duplicate admissible context"
                    )

                expected.add(key)

            if not expected:
                raise ValueError(
                    "Empty admissible universe"
                )

            if not expected.issubset(full_universe):
                raise ValueError(
                    "Invalid admissible universe"
                )

        for version, rows in self.versions.items():

            seen = set()

            for row in rows:

                for field in self.attributes:

                    if field not in row:
                        raise ValueError(
                            f"Missing attribute: {field}"
                        )

                    if not self.valid_value(
                        field, row[field]
                    ):
                        raise ValueError(
                            f"Invalid category: {field}"
                        )

                outcome = row.get("outcome")

                if not isinstance(outcome, str) or not outcome:
                    raise ValueError(
                        "Missing or invalid outcome"
                    )

                key = self.context_key(row)

                if key in seen:
                    raise ValueError(
                        "Duplicate modeled context"
                    )

                seen.add(key)

            if seen != expected:
                raise ValueError(
                    f"Incomplete universe: {version}"
                )


    def analyze(self, version, facts):

        if not isinstance(facts, dict):
            raise ValueError("Facts must be an object")

        if version not in self.versions:

            return {
                "status": "UNSUPPORTED_VERSION",
                "candidate": None,
            }

        unexpected = set(facts) - set(self.attributes)

        if unexpected:

            return {
                "status": "INVALID_CONTEXT",
                "candidate": None,
                "unexpected_fields": sorted(unexpected),
            }

        observed = {
            field: value
            for field, value in facts.items()
            if value is not None
        }

        for field, value in observed.items():

            if not self.valid_value(field, value):

                return {
                    "status": "INVALID_CONTEXT",
                    "candidate": None,
                    "invalid_field": field,
                }

        compatible = [
            row
            for row in self.versions[version]
            if all(
                self.strict_equal(row[field], value)
                for field, value in observed.items()
            )
        ]

        if not compatible:

            return {
                "status": "OUTSIDE_MODELED_CONTEXT",
                "candidate": None,
            }

        missing = [
            field
            for field in self.attributes
            if field not in observed
        ]

        refinement = self.granulator.refine(
            compatible,
            missing,
        )

        inspection = refinement["inspection"]

        result = {
            "version": version,
            "candidate": None,
            "observed_context": observed,
            "compatible_contexts": compatible,
            "possible_outcomes":
                inspection["known_outcomes"],
            "refinement": refinement,
            "evidence_review": "NOT_ESTABLISHED",
        }

        if refinement["status"] == "DECISION_PRESERVING":

            result["status"] = "MODEL_SUPPORTED_CANDIDATE"

            result["candidate"] = (
                inspection["known_outcomes"][0]
            )

        elif refinement["status"] == "REFINEMENT_REQUIRED":

            result["status"] = "ASK"

            result["missing_fields"] = [
                refinement["refinement_field"]
            ]

        else:

            result["status"] = "UNRESOLVED"

            result["missing_fields"] = []

        return deepcopy(result)


    def compare_versions(self, old_version, new_version):

        if (
            old_version not in self.versions
            or new_version not in self.versions
        ):
            raise ValueError("Unsupported version")

        return self.reduct_engine.compare(
            self.versions[old_version],
            self.versions[new_version],
            list(self.attributes),
        )
