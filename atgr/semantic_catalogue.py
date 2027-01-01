import json
import math

from pathlib import Path

from atgr.binding_integrity import canonical_digest


def proposition_binding(result):

    if result.get("status") != "MODEL_SUPPORTED_CANDIDATE":
        return None

    if result.get("candidate") is None:
        return None

    nodes = result.get(
        "evidence_graph", {}
    ).get("nodes", [])

    structural = next(
        (
            node for node in nodes
            if node.get("node_id") == "structural_evidence"
        ),
        {},
    )

    evidence = structural.get(
        "metadata", {}
    ).get("evidence")

    if (
        structural.get("status") != "PASS"
        or not evidence
        or not result.get("modeled_scope")
        or not result.get("source_text_sha256")
    ):
        return None

    return {
        "domain": "beijing_housing",
        "date": result["application_date"],
        "scope": result["modeled_scope"],
        "candidate": result["candidate"],
        "source_sha256": result["source_text_sha256"],
        "evidence_sha256": canonical_digest(evidence),
    }


def control_passed(items, expected):

    if len(items) < 2:
        return False

    fingerprints = {
        item["premise_sha256"]
        for item in items
    }

    if len(fingerprints) != len(items):
        return False

    expected_status = {
        "entailment": "SEMANTIC_SUPPORT",
        "contradiction": "SEMANTIC_CONTRADICTION",
    }[expected]

    for item in items:

        scores = item["scores"]

        if set(scores) != {
            "entailment",
            "neutral",
            "contradiction",
        }:
            return False

        if not all(
            type(value) in (int, float)
            and math.isfinite(value)
            and 0 <= value <= 1
            for value in scores.values()
        ):
            return False

        if abs(sum(scores.values()) - 1) > 0.001:
            return False

        if (
            item["prediction"] != expected
            or item["status"] != expected_status
            or scores[expected] < 0.80
        ):
            return False

    return True


class SemanticCatalogue:

    ARTIFACT = Path(
        "knowledge/semantic_diagnostics.json"
    )

    MANIFEST = Path(
        "knowledge/semantic_diagnostics_manifest.json"
    )

    def evaluate(self, result):

        response = {
            "applicable": True,
            "status": "UNKNOWN",
            "contradiction": False,
            "independent_review": "PENDING",
            "threshold_calibrated": False,
            "assessment_scope":
                "Recorded source-bound NLI diagnostics",
        }

        binding = proposition_binding(result)

        if binding is None:

            response["reason"] = "No eligible proposition"
            return response

        try:

            data = json.loads(
                self.ARTIFACT.read_text(
                    encoding="utf-8-sig"
                )
            )

            manifest = json.loads(
                self.MANIFEST.read_text(
                    encoding="utf-8-sig"
                )
            )

            if canonical_digest(data) != manifest["sha256"]:
                raise ValueError(
                    "Semantic catalogue fingerprint mismatch"
                )

            key = canonical_digest(binding)

            matches = [
                entry for entry in data["entries"]
                if entry["binding_sha256"] == key
                and entry["binding"] == binding
            ]

            if len(matches) != 1:

                response["reason"] = (
                    "No unique matching assessment"
                )

                return response

            entry = matches[0]

            positive = control_passed(
                entry["positive"], "entailment"
            )

            negative = control_passed(
                entry["negative"], "contradiction"
            )

            response.update({
                "proposition_id": entry["proposition_id"],
                "binding_sha256": key,
                "binding_matched": True,
                "catalogue_integrity": "PASS",
                "positive_control_passed": positive,
                "negative_control_passed": negative,
                "positive_stability":
                    entry["positive_stability"],
                "negative_stability":
                    entry["negative_stability"],
                "diagnostic_status": (
                    "PAIRED_CONTROL_PASSED"
                    if positive and negative
                    else "UNRESOLVED"
                ),
                "model": data["model"],
                "status": (
                    "PASS" if positive and negative
                    else "UNKNOWN"
                ),
                "acceptance_authorized": False,
            })

        except (
            OSError, ValueError, TypeError,
            KeyError, AttributeError
        ) as exc:

            response["reason"] = str(exc)
            response["catalogue_integrity"] = "UNAVAILABLE_OR_INVALID"

        return response
