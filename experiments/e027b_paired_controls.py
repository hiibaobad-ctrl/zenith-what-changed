import json
from pathlib import Path

path = Path(
    "experiments/e027_proposition_semantics.json"
)

data = json.loads(
    path.read_text(encoding="utf-8-sig")
)

reports = {
    item["case_id"]: item
    for item in data["reports"]
}

threshold = 0.80


def assess(report, expected):

    evaluations = report["evaluations"]

    if len(evaluations) < 2:
        return False

    fingerprints = {
        item["sha256"]
        for item in evaluations
    }

    if len(fingerprints) != len(evaluations):
        return False

    for item in evaluations:

        result = item["semantic"]

        expected_status = {
            "entailment": "SEMANTIC_SUPPORT",
            "contradiction": "SEMANTIC_CONTRADICTION",
        }[expected]

        if result.get("status") != expected_status:
            return False

        if result.get("prediction") != expected:
            return False

        score = result.get(
            "scores", {}
        ).get(expected, 0)

        if score < threshold:
            return False

    return True


results = []

for key in (
    "old_0",
    "old_1",
    "old_2_PLUS",
    "new",
):

    positive = reports[key + "_positive"]
    negative = reports[key + "_negative"]

    positive_pass = assess(
        positive, "entailment"
    )

    negative_pass = assess(
        negative, "contradiction"
    )

    status = (
        "PAIRED_CONTROL_PASSED"
        if positive_pass and negative_pass
        else "UNRESOLVED"
    )

    result = {
        "proposition": key,
        "positive_control_passed": positive_pass,
        "negative_control_passed": negative_pass,
        "positive_stability":
            positive["stability"]["status"],
        "negative_stability":
            negative["stability"]["status"],
        "status": status,
        "independent_review": "PENDING",
        "acceptance_authorized": False,
    }

    results.append(result)

    print(json.dumps(result, indent=2))


summary = {
    "experiment": "E027B",
    "threshold": threshold,
    "threshold_calibrated": False,
    "total_pairs": len(results),
    "passed_pairs": sum(
        r["status"] == "PAIRED_CONTROL_PASSED"
        for r in results
    ),
    "unresolved_pairs": sum(
        r["status"] == "UNRESOLVED"
        for r in results
    ),
    "evaluation_scope":
        "Paired source-bound diagnostic controls",
    "independent_review": "PENDING",
    "results": results,
}

output = Path(
    "docs/validation/e027_paired_controls.json"
)

output.parent.mkdir(
    parents=True,
    exist_ok=True,
)

output.write_text(
    json.dumps(summary, indent=2),
    encoding="utf-8",
)

print("\n=== E027B SUMMARY ===")
print(json.dumps(summary, indent=2))
