import json

from pathlib import Path

from atgr.historical_reasoner import HistoricalReasoner
from atgr.binding_integrity import canonical_digest
from atgr.semantic_catalogue import proposition_binding
from atgr.verification import SourceVerifier, fingerprint


data = json.loads(
    Path(
        "experiments/e027_proposition_semantics.json"
    ).read_text(encoding="utf-8-sig")
)

reports = {
    report["case_id"]: report
    for report in data["reports"]
}

engine = HistoricalReasoner()

entries = []


def compact(report, expected_premises):

    results = []

    for item in report["evaluations"]:

        semantic = item["semantic"]

        premise = semantic["premise"]

        if premise != expected_premises[item["level"]]:
            raise ValueError("Evidence representation mismatch")

        if fingerprint(premise) != item["sha256"]:
            raise ValueError("Premise fingerprint mismatch")

        if semantic["hypothesis"] != report["hypothesis"]:
            raise ValueError("Hypothesis mismatch")

        results.append({
            "level": item["level"],
            "premise_sha256": item["sha256"],
            "hypothesis_sha256":
                fingerprint(semantic["hypothesis"]),
            "scores": semantic["scores"],
            "prediction": semantic["prediction"],
            "status": semantic["status"],
        })

    if len(results) != len(expected_premises):
        raise ValueError("Incomplete semantic observations")

    return results


for key, count in (
    ("old_0", 0),
    ("old_1", 1),
    ("old_2_PLUS", 2),
    ("new", None),
):

    day = (
        engine.DATES[1]
        if key == "new"
        else engine.DATES[0]
    )

    result = engine.analyze({
        **engine.REQUIRED_SCOPE,
        "application_date": day,
        "commercial_record_count": count,
    })

    binding = proposition_binding(result)

    if binding is None:
        raise ValueError("Cannot bind proposition")

    positive = reports[key + "_positive"]
    negative = reports[key + "_negative"]

    if key != "new":

        category = key[4:]

        row = next(
            item
            for item in engine.bindings["old_bindings"]
            if item["category"] == category
        )

        condition = row["condition_cell"]["text"]
        decision = row["decision_cell"]["text"]

        premises = {
            "G0_ROW_CELLS":
                condition + "\n" + decision,
            "G1_LABELED_ROW":
                "\u501f\u6b3e\u7533\u8bf7\u4eba"
                "\u4f4f\u623f\u53ca\u8d37\u6b3e\u60c5\u51b5"
                "\uff1a" + condition +
                "\n\u9002\u7528\u653f\u7b56\uff1a" +
                decision,
        }

        for report in (positive, negative):

            if (
                report["row_index"] != row["row_index"]
                or report["source_id"] != row["source_id"]
                or report["candidate"] != result["candidate"]
            ):
                raise ValueError("Historical proposition mismatch")

    else:

        source = SourceVerifier(
            "beijing_evidence.json"
        )

        document = source.load(
            "official_2023_policy"
        )

        lines = [
            line.strip()
            for line in document["text"].splitlines()
            if line.strip()
        ]

        start, end = positive["source_line_range"]

        if not 0 <= start < end <= len(lines):
            raise ValueError("Invalid source passage")

        for report in (positive, negative):

            if (
                report["source_id"] != document["source_id"]
                or report["source_hash"] != binding["source_sha256"]
                or report["source_line_range"] != [start, end]
            ):
                raise ValueError("Updated proposition mismatch")

        premises = {
            "G0_POLICY_PASSAGE":
                "\n".join(lines[start:end]),
            "G1_LOCAL_CONTEXT":
                "\n".join(
                    lines[max(0, start-1):end+1]
                ),
        }

    entries.append({
        "proposition_id": key,
        "binding": binding,
        "binding_sha256": canonical_digest(binding),
        "positive": compact(positive, premises),
        "negative": compact(negative, premises),
        "positive_stability":
            positive["stability"]["status"],
        "negative_stability":
            negative["stability"]["status"],
    })


catalogue = {
    "schema_version": "1.0",
    "experiment": "E027/E027B",
    "model":
        "MoritzLaurer/mDeBERTa-v3-base-mnli-xnli",
    "threshold": 0.80,
    "threshold_calibrated": False,
    "independent_review": "PENDING",
    "entries": entries,
}

manifest = {
    "sha256": canonical_digest(catalogue),
    "scope": "Recorded semantic diagnostics",
    "independent_authentication": "NOT_ESTABLISHED",
}

for filename, content in (
    ("semantic_diagnostics.json", catalogue),
    ("semantic_diagnostics_manifest.json", manifest),
):

    Path("knowledge", filename).write_text(
        json.dumps(content, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

print("E030B: Exported", len(entries), "bound assessments")
print("Catalogue fingerprint:", manifest["sha256"])
