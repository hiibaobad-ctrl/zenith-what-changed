import json

from pathlib import Path

from atgr.verification import (
    SourceVerifier,
    normalize,
    fingerprint,
)

from atgr.source_manifest import SourceManifestVerifier
from atgr.structural_binding import StructuralPolicyBinder
from atgr.semantic import SemanticVerifier
from atgr.semantic_stability import SemanticStabilityProfiler


manifest = SourceManifestVerifier().validate()

bindings = StructuralPolicyBinder().build()

source = SourceVerifier("beijing_evidence.json")

model_path = Path("models/mdeberta-nli")

if not (model_path / "config.json").is_file():
    raise RuntimeError("Local NLI model unavailable")

semantic = SemanticVerifier(
    model_id=str(model_path.resolve()),
    threshold=0.80,
)

profiler = SemanticStabilityProfiler()

print("MODEL LOADED")
print("DEVICE:", semantic.device)
print("SOURCE VALIDATION:", manifest["status"])


def evaluate(case_id, hypothesis, premises, expected):

    evaluations = []
    seen = set()

    for level, premise in premises:

        digest = fingerprint(premise)

        if digest in seen:
            continue

        seen.add(digest)

        result = semantic.verify(
            premise,
            hypothesis,
        )

        evaluations.append({
            "level": level,
            "sha256": digest,
            "semantic": result,
        })

    stability = profiler.evaluate(evaluations)

    report = {
        "case_id": case_id,
        "hypothesis": hypothesis,
        "expected_control_label": expected,
        "stability": stability,
        "evaluations": evaluations,
    }

    print(json.dumps({
        "case": case_id,
        "expected": expected,
        "predictions": [
            item["semantic"].get("prediction")
            for item in evaluations
        ],
        "stability": stability["status"],
        "support_count":
            stability.get("support_count", 0),
        "contradiction_count":
            stability.get("contradiction_count", 0),
    }, ensure_ascii=False))

    return report


reports = []

for binding in bindings["old_bindings"]:

    category = binding["category"]

    condition = binding["condition_cell"]["text"]
    decision = binding["decision_cell"]["text"]

    premises = [
        (
            "G0_ROW_CELLS",
            condition + "\n" + decision,
        ),
        (
            "G1_LABELED_ROW",
            "借款申请人住房及贷款情况：" +
            condition +
            "\n适用政策：" +
            decision,
        ),
    ]

    positive = (
        "在该分类表的适用范围内，"
        + condition
        + "，处理结果为"
        + decision
        + "。"
    )

    if binding["outcome"] == "NOT_GRANTED":

        negative = (
            "在该分类表的适用范围内，"
            + condition
            + "，应当获得住房贷款。"
        )

    else:

        negative = (
            "在该分类表的适用范围内，"
            + condition
            + "，不适用"
            + decision
            + "。"
        )

    for label, hypothesis, expected in (
        ("positive", positive, "entailment"),
        ("negative", negative, "contradiction"),
    ):

        report = evaluate(
            "old_" + category + "_" + label,
            hypothesis,
            premises,
            expected,
        )

        report["source_id"] = binding["source_id"]
        report["row_index"] = binding["row_index"]
        report["candidate"] = binding["outcome"]

        reports.append(report)


new_evidence = bindings["new_evidence"]

document = source.load(new_evidence["source_id"])

if document["sha256"] != new_evidence["source_hash"]:
    raise RuntimeError("Source binding fingerprint mismatch")

lines = [
    line.strip()
    for line in document["text"].splitlines()
    if line.strip()
]

anchors = new_evidence["anchors"][:3]

matches = []

for start in range(len(lines)):

    if normalize(anchors[0]) not in normalize(lines[start]):
        continue

    for end in range(
        start + 1,
        min(len(lines), start + 20) + 1,
    ):

        passage = "\n".join(lines[start:end])

        normalized = normalize(passage)

        cursor = 0

        for anchor in anchors:

            position = normalized.find(
                normalize(anchor),
                cursor,
            )

            if position == -1:
                break

            cursor = position + len(normalize(anchor))

        else:

            matches.append((start, end))
            break


if not matches:
    raise RuntimeError("Cannot locate complete policy passage")

start, end = min(
    matches,
    key=lambda x: (x[1] - x[0], x[0]),
)

premises = [
    (
        "G0_POLICY_PASSAGE",
        "\n".join(lines[start:end]),
    ),
    (
        "G1_LOCAL_CONTEXT",
        "\n".join(
            lines[max(0, start - 1):end + 1]
        ),
    ),
]

print("NEW POLICY SOURCE LINES:", start, end)

condition = (
    "在北京市无住房且全国范围内无公积金贷款，"
    "并满足该条款规定的其他条件"
)

positive = (
    condition +
    "的借款申请人适用首套住房公积金贷款政策。"
)

negative = (
    condition +
    "的借款申请人不得适用首套住房公积金贷款政策。"
)

for label, hypothesis, expected in (
    ("positive", positive, "entailment"),
    ("negative", negative, "contradiction"),
):

    report = evaluate(
        "new_" + label,
        hypothesis,
        premises,
        expected,
    )

    report["source_id"] = new_evidence["source_id"]
    report["source_hash"] = document["sha256"]
    report["source_line_range"] = [start, end]

    reports.append(report)


summary = {
    "propositions": len(reports),
    "semantic_evaluations": sum(
        len(report["evaluations"])
        for report in reports
    ),
    "control_label_matches": sum(
        item["semantic"].get("prediction")
        == report["expected_control_label"]
        for report in reports
        for item in report["evaluations"]
    ),
    "consistent_support": sum(
        report["stability"]["status"]
        == "CONSISTENT_SUPPORT"
        for report in reports
    ),
    "semantic_disagreements": sum(
        report["stability"]["status"]
        == "SEMANTIC_DISAGREEMENT"
        for report in reports
    ),
    "independent_review": "PENDING",
    "evaluation_scope":
        "Source-bound diagnostic controls",
}

output = {
    "summary": summary,
    "reports": reports,
}

Path(
    "experiments/e027_proposition_semantics.json"
).write_text(
    json.dumps(output, ensure_ascii=False, indent=2),
    encoding="utf-8",
)

print("\n=== E027 SUMMARY ===")
print(json.dumps(summary, indent=2))
