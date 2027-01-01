from itertools import product


class ContextualApplicabilityGate:

    VERSION = "1.0"

    MAX_CELLS = 4096

    @classmethod
    def region(cls, universe, scope):

        if not isinstance(universe, dict) or not universe:
            raise ValueError("Invalid universe")

        if not isinstance(scope, dict):
            raise ValueError("Invalid scope")

        if set(scope) != set(universe):
            raise ValueError(
                "Scope must explicitly specify every dimension"
            )

        dimensions = sorted(universe)

        selections = []

        size = 1

        for dimension in dimensions:

            allowed = universe[dimension]
            selected = scope[dimension]

            if (
                not isinstance(allowed, list)
                or not allowed
                or not isinstance(selected, list)
                or not selected
            ):
                raise ValueError(
                    "Invalid dimension values"
                )

            for value in allowed + selected:

                if type(value) not in (
                    str, int, bool
                ):
                    raise ValueError(
                        "Unsupported categorical value"
                    )

            allowed_keys = {
                (type(value).__name__, value)
                for value in allowed
            }

            selected_keys = {
                (type(value).__name__, value)
                for value in selected
            }

            if len(allowed_keys) != len(allowed):
                raise ValueError(
                    "Duplicate universe values"
                )

            if len(selected_keys) != len(selected):
                raise ValueError(
                    "Duplicate scope values"
                )

            if not selected_keys <= allowed_keys:
                raise ValueError(
                    "Scope outside declared universe"
                )

            size *= len(selected_keys)

            if size > cls.MAX_CELLS:
                raise ValueError(
                    "Scope exceeds computational limit"
                )

            selections.append(selected_keys)

        return set(product(*selections))

    def evaluate(
        self,
        universe,
        evidence_scope,
        hypothesis_scope,
    ):

        base = {
            "gate_version": self.VERSION,
            "assessment_origin":
                "SUPPLIED_SCOPE_RELATION",
            "scope_provenance_verified": False,
            "factual_acceptance_authorized": False,
        }

        if (
            evidence_scope is None
            or hypothesis_scope is None
        ):

            return {
                **base,
                "status": "UNKNOWN_APPLICABILITY",
                "claim_coverage": None,
                "jaccard_similarity": None,
                "semantic_evaluation_permitted": False,
            }

        evidence = self.region(
            universe, evidence_scope
        )

        hypothesis = self.region(
            universe, hypothesis_scope
        )

        overlap = evidence & hypothesis

        union = evidence | hypothesis

        coverage = len(overlap) / len(hypothesis)

        similarity = len(overlap) / len(union)

        if hypothesis <= evidence:

            status = "FULL_APPLICABILITY"

        elif not overlap:

            status = "DISJOINT_SCOPES"

        else:

            status = "PARTIAL_APPLICABILITY"

        return {
            **base,
            "status": status,
            "evidence_region_size": len(evidence),
            "hypothesis_region_size": len(hypothesis),
            "intersection_size": len(overlap),
            "uncovered_region_size":
                len(hypothesis - evidence),
            "claim_coverage": coverage,
            "jaccard_similarity": similarity,
            "semantic_evaluation_permitted": False,
            "requires_independent_scope_review": True,
        }
