import hashlib
import json
import statistics
from pathlib import Path
from collections import Counter

ROOT = Path("evaluation")
SOURCE = Path.home() / "Downloads/e045_qwen_predictions.json"

EXPECTED_SHA = (
    "db42c1469a25d849094f3dc379207e6d6"
    "f5ece53f5147336f4e3206e6552613c"
)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

if not SOURCE.is_file():
    raise FileNotFoundError(
        "Place the original Qwen predictions JSON in Downloads."
    )

assert sha(SOURCE) == EXPECTED_SHA, "Prediction fingerprint mismatch"

qwen = load(SOURCE)

deterministic = load(
    ROOT / "results/e045_deterministic_comparison.json"
)

predictions = deterministic["predictions"]
# Validate original inference configuration.

assert qwen["model"] == "qwen3:8b"
assert qwen["temperature"] == 0
assert qwen["seed"] == 42
assert qwen["think"] is False
assert qwen["symbolic_engine_used"] is False
assert qwen["reference_labels_accessed"] is False
assert qwen["manual_corrections"] is False

original_input = ROOT / "datasets/e045_qwen_input.json"

assert sha(original_input) == qwen["input_sha256"], (
    "Original benchmark input fingerprint mismatch"
)

input_data = load(original_input)

expected_queries = {
    row["id"]: row
    for row in input_data["queries"]
}

qwen_rows = []

for record in qwen["records"]:

    row = dict(record)

    row["id"] = record["query_id"]

    assert record["query"] == expected_queries[row["id"]], (
        f"Query content mismatch: {row['id']}"
    )

    # Accommodate the original artifact's naming convention.
    if "prediction" not in row:
        for key in (
            "normalized_prediction",
            "normalized_decision",
            "decision",
        ):
            if key in row:
                row["prediction"] = row[key]
                break

    if "parse_status" not in row:
        if "parsing_status" in row:
            row["parse_status"] = row["parsing_status"]

    if "raw_response" not in row:

        for key in (
            "raw_model_response",
            "raw_output",
            "raw_text",
            "response_text",
            "raw_provider_response",
            "provider_response",
        ):

            if key not in row:
                continue

            value = row[key]

            if isinstance(value, str):
                row["raw_response"] = value
                break

            if isinstance(value, dict):

                message = value.get("message", {})

                if isinstance(message, dict):
                    content = message.get("content")

                    if isinstance(content, str):
                        row["raw_response"] = content
                        break

                if isinstance(value.get("response"), str):
                    row["raw_response"] = value["response"]
                    break

    if isinstance(row.get("raw_response"), dict):

        value = row["raw_response"]

        if isinstance(value.get("message"), dict):
            row["raw_response"] = value["message"]["content"]
        elif isinstance(value.get("response"), str):
            row["raw_response"] = value["response"]

    if "latency_ms" not in row:
        for key in (
            "inference_latency_ms",
            "elapsed_ms",
            "request_latency_ms",
        ):
            if key in row:
                row["latency_ms"] = row[key]
                break

    required = {
        "id",
        "prediction",
        "parse_status",
        "raw_response",
        "latency_ms",
    }

    missing = required - set(row)

    if missing:
        raise RuntimeError(
            f"Unrecognized record fields: {sorted(missing)}; "
            f"Available fields: {list(record.keys())}"
        )

    qwen_rows.append(row)

print("QWEN CONFIGURATION: PASS")
print("ORIGINAL INPUT FINGERPRINT: PASS")
print("QUERY CONTENT ALIGNMENT: PASS")
print("QWEN RECORD SCHEMA: PASS")


assert len(predictions) == 36
assert len(qwen_rows) == 36

reference_ids = {r["id"] for r in predictions}
qwen_ids = {r["id"] for r in qwen_rows}

assert len(qwen_ids) == 36
assert qwen_ids == reference_ids

allowed = {
    "SUPPORTED",
    "UNSUPPORTED",
    "ASK",
    "ABSTAIN",
}

for row in qwen_rows:

    assert row["prediction"] in allowed
    # Independently verify successful parsing from raw output.
    assert isinstance(row["raw_response"], str)
    assert row["raw_response"].strip().upper() in allowed
    assert row["raw_response"].strip().upper() == row["prediction"]
    assert row["parse_status"] is not None
    assert not any(
        token in str(row["parse_status"]).upper()
        for token in ("ERROR", "INVALID", "FAIL")
    )


    assert (
        row["raw_response"].strip().upper()
        == row["prediction"]
    )

    assert row["latency_ms"] >= 0

distribution = dict(
    Counter(r["prediction"] for r in qwen_rows)
)

assert distribution == {
    "SUPPORTED": 17,
    "UNSUPPORTED": 18,
    "ASK": 1,
}

lookup = {
    row["id"]: row
    for row in qwen_rows
}

records = []

for row in predictions:

    received = lookup[row["id"]]

    records.append({
        **row,
        "B1_qwen": received["prediction"],
        "B1_latency_ms": received["latency_ms"],
        "B1_raw_response": received["raw_response"],
    })

LABELS = ["SUPPORTED", "UNSUPPORTED", "ASK"]

SYSTEMS = [
    "B0_unconditional",
    "B1_qwen",
    "B2_static",
    "M1_whatchanged",
]

def calculate_metrics(system):

    total = len(records)

    correct = sum(
        r[system] == r["reference"]
        for r in records
    )

    answered = [
        r for r in records
        if r[system] in {
            "SUPPORTED",
            "UNSUPPORTED",
        }
    ]

    correct_answers = sum(
        r[system] == r["reference"]
        for r in answered
    )

    class_metrics = {}

    for label in LABELS:

        tp = sum(
            r[system] == label
            and r["reference"] == label
            for r in records
        )

        fp = sum(
            r[system] == label
            and r["reference"] != label
            for r in records
        )

        fn = sum(
            r[system] != label
            and r["reference"] == label
            for r in records
        )

        precision = tp / (tp + fp) if tp + fp else 0
        recall = tp / (tp + fn) if tp + fn else 0

        f1 = (
            2 * precision * recall
            / (precision + recall)
            if precision + recall else 0
        )

        class_metrics[label] = {
            "precision": precision,
            "recall": recall,
            "f1": f1,
            "support": tp + fn,
        }

    confusion = {
        label: {
            predicted: sum(
                r["reference"] == label
                and r[system] == predicted
                for r in records
            )
            for predicted in LABELS + ["ABSTAIN"]
        }
        for label in LABELS
    }

    return {
        "cases": total,
        "correct": correct,
        "accuracy": correct / total,

        "macro_f1": sum(
            m["f1"]
            for m in class_metrics.values()
        ) / len(LABELS),

        "answer_coverage": len(answered) / total,

        "selective_accuracy": (
            correct_answers / len(answered)
            if answered else None
        ),

        "incorrect_definitive_answers": (
            len(answered) - correct_answers
        ),

        "clarification_recall": (
            class_metrics["ASK"]["recall"]
        ),

        "missed_required_clarifications": sum(
            r["reference"] == "ASK"
            and r[system] != "ASK"
            for r in records
        ),

        "unnecessary_clarifications": sum(
            r["reference"] != "ASK"
            and r[system] == "ASK"
            for r in records
        ),

        "class_metrics": class_metrics,
        "confusion_matrix": confusion,
    }

summary = {
    system: calculate_metrics(system)
    for system in SYSTEMS
}

# Independently recompute temporal change detection.

by_context = {
    (
        r["version"],
        json.dumps(r["facts"], sort_keys=True),
    ): r
    for r in records
}

temporal = []

for case in deterministic["temporal_cases"]:

    facts = json.dumps(
        case["facts"],
        sort_keys=True,
    )

    before = by_context[
        (case["before_version"], facts)
    ]

    after = by_context[
        (case["after_version"], facts)
    ]

    observed_change = (
        before["reference"] != after["reference"]
    )

    item = {
        "before_version": case["before_version"],
        "after_version": case["after_version"],
        "facts": case["facts"],
        "reference_changed": observed_change,
    }

    for system in SYSTEMS:

        old = before[system]
        new = after[system]

        if old not in LABELS[:2] or new not in LABELS[:2]:
            item[system] = None
        else:
            item[system] = old != new

    temporal.append(item)

for system in SYSTEMS:

    summary[system]["temporal_change_accuracy"] = (
        sum(
            r[system] == r["reference_changed"]
            for r in temporal
        ) / len(temporal)
    )

    summary[system]["temporal_changes_detected"] = sum(
        r[system] is True
        and r["reference_changed"] is True
        for r in temporal
    )

    summary[system]["temporal_false_positives"] = sum(
        r[system] is True
        and r["reference_changed"] is False
        for r in temporal
    )

    summary[system]["temporal_unresolved"] = sum(
        r[system] is None
        for r in temporal
    )

    summary[system]["actual_temporal_changes"] = sum(
        r["reference_changed"]
        for r in temporal
    )

# Latency reporting. Keep cold-start and subsequent
# requests separate.

latencies = [
    row["latency_ms"]
    for row in qwen_rows
]

summary["B1_qwen"]["latency_ms"] = {
    "mean": statistics.mean(latencies),
    "median": statistics.median(latencies),
    "first_request": latencies[0],
    "subsequent_mean": statistics.mean(latencies[1:]),
    "subsequent_min": min(latencies[1:]),
    "subsequent_max": max(latencies[1:]),
}

symbolic_latency = [
    row["M1_latency_ms"]
    for row in records
]

summary["M1_whatchanged"]["latency_ms"] = {
    "mean": statistics.mean(symbolic_latency),
    "median": statistics.median(symbolic_latency),
}

disagreements = [
    {
        "id": r["id"],
        "version": r["version"],
        "facts": r["facts"],
        "category": r["category"],
        "reference": r["reference"],
        "qwen": r["B1_qwen"],
        "whatchanged": r["M1_whatchanged"],
        "raw_qwen_response": r["B1_raw_response"],
    }
    for r in records
    if r["B1_qwen"] != r["reference"]
]

report = {
    "experiment_id": "E045_FINAL",
    "status": "COMPARATIVE_EVALUATION_COMPLETE",
    "qwen_prediction_sha256": sha(SOURCE),
    "query_count": 36,
    "summary": summary,
    "temporal_cases": temporal,
    "qwen_disagreements": disagreements,
    "predictions": records,
    "limitations": [
        "Controlled known-evidence reasoning benchmark.",
        "Reference labels derive from the shared runtime table.",
        "Single Qwen model and inference configuration.",
        "Qwen and symbolic engine executed on different machines.",
        "Latency is descriptive, not a hardware-controlled speedup.",
        "No automatic knowledge extraction comparison.",
        "No independent cross-domain generalization claim.",
        "Provider responses and predictions are teammate-reported.",
    ],
}

output = ROOT / "results/e045_final_comparison.json"

output.write_bytes(
    (
        json.dumps(
            report,
            indent=2,
            ensure_ascii=False,
        ) + "\n"
    ).encode("utf-8")
)

# Preserve the exact original prediction artifact.

original = ROOT / "results/e045_qwen_predictions.json"

original.write_bytes(SOURCE.read_bytes())

assert sha(original) == EXPECTED_SHA

print("ORIGINAL QWEN FINGERPRINT: PASS")
print("QUERY ID ALIGNMENT: PASS")
print("RAW RESPONSE CONSISTENCY: PASS")

for system, result in summary.items():

    print("\nSYSTEM:", system)

    for key, value in result.items():

        if key not in (
            "class_metrics",
            "confusion_matrix",
        ):
            print(key, ":", value)

print("\nQWEN CONFUSION MATRIX")

print(json.dumps(
    summary["B1_qwen"]["confusion_matrix"],
    indent=2,
))

print("\nQWEN DISAGREEMENTS:", len(disagreements))

for row in disagreements:
    print(
        row["id"],
        row["version"],
        row["facts"],
        "Expected:", row["reference"],
        "Qwen:", row["qwen"],
    )

print("\nFINAL REPORT:", output)
print("SHA256:", sha(output))
print("E045 FINAL SCORING COMPLETE")
