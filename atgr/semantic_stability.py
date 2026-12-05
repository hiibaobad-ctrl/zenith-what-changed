from statistics import mean, pstdev


class SemanticStabilityProfiler:

    def evaluate(self, evaluations, skipped=0):

        if skipped < 0:
            raise ValueError("Invalid skipped count")

        valid = []

        for item in evaluations:

            result = item.get("semantic", {})

            scores = result.get("scores", {})

            if not all(
                key in scores
                for key in (
                    "entailment",
                    "neutral",
                    "contradiction",
                )
            ):
                continue

            valid.append(result)

        total = len(evaluations) + skipped

        if not valid:

            return {
                "status": "NO_VALID_PREDICTIONS",
                "coverage": 0.0,
                "prediction_count": 0,
            }

        entailment = [
            r["scores"]["entailment"]
            for r in valid
        ]

        contradiction = [
            r["scores"]["contradiction"]
            for r in valid
        ]

        labels = [
            r.get("prediction")
            for r in valid
        ]

        support_count = sum(
            r["status"] == "SEMANTIC_SUPPORT"
            for r in valid
        )

        contradiction_count = sum(
            r["status"] == "SEMANTIC_CONTRADICTION"
            for r in valid
        )

        transitions = sum(
            left != right
            for left, right in zip(
                labels, labels[1:]
            )
        )

        if support_count and contradiction_count:

            status = "SEMANTIC_DISAGREEMENT"

        elif contradiction_count:

            status = "CONTRADICTION_DETECTED"

        elif not support_count:

            status = "INSUFFICIENT_SUPPORT"

        elif support_count < len(valid):

            status = "CONTEXT_SENSITIVE_SUPPORT"

        else:

            status = "CONSISTENT_SUPPORT"

        return {
            "status": status,
            "prediction_count": len(valid),
            "coverage": len(valid) / total,
            "support_count": support_count,
            "support_frequency":
                support_count / len(valid),
            "contradiction_count":
                contradiction_count,
            "min_entailment": min(entailment),
            "max_entailment": max(entailment),
            "mean_entailment": mean(entailment),
            "std_entailment": pstdev(entailment),
            "entailment_range":
                max(entailment) - min(entailment),
            "max_contradiction":
                max(contradiction),
            "prediction_transitions": transitions,
            "search_complete":
                len(valid) == total,
            "verification_scope":
                "Observed semantic stability only",
        }
