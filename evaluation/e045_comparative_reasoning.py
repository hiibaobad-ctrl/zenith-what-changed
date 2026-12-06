import hashlib
import itertools
import json
import subprocess
import time

from pathlib import Path
from collections import Counter

from atgr.persistent_knowledge_service import PersistentKnowledgeService
from tempfile import TemporaryDirectory


ROOT = Path("evaluation")

SOURCE = ROOT / "results/e043_historical_comparison.json"

raw = json.loads(SOURCE.read_text(encoding="utf-8-sig"))
observations = raw["cases"]

assert len(observations) == 18
assert all(r["invariant_pass"] for r in observations)

versions = ["3.34.1", "3.35.0", "3.45.1"]
tables = sorted({r["table_type"] for r in observations})
operations = sorted({r["operation"] for r in observations})

assert len(tables) == 2
assert len(operations) == 3

attributes = {
    "table_type": tables,
    "operation": operations,
}

contexts = [
    dict(zip(attributes, values))
    for values in itertools.product(*attributes.values())
]

# Runtime observations constitute the shared knowledge input.
rows = {v: [] for v in versions}

for observation in observations:

    status = observation["treatment_status"]

    assert status in {"SUPPORTED", "REJECTED"}

    rows[observation["version"]].append({
        "table_type": observation["table_type"],
        "operation": observation["operation"],
        "outcome": (
            "SUPPORTED"
            if status == "SUPPORTED"
            else "UNSUPPORTED"
        ),
    })

for version in versions:

    assert len(rows[version]) == 6

    unique_contexts = {
        (r["table_type"], r["operation"])
        for r in rows[version]
    }

    assert len(unique_contexts) == 6

model = {
    "schema_version": "1.0",
    "domain": "sqlite_returning",
    "claim_id": "SQLITE_RETURNING_RUNTIME_SUPPORT",
    "claim": (
        "The tested SQLite operation supports "
        "RETURNING under the specified table context."
    ),
    "attributes": attributes,
    "admissible": contexts,
    "versions": rows,
    "sources": {
        "E043": (
            "evaluation/results/"
            "e043_historical_comparison.json"
        )
    },
    "provenance": "Controlled E043 runtime observations",
    "review_status": "INTERNAL_EXPERIMENT",
}


def write_json(path, value):

    path.parent.mkdir(parents=True, exist_ok=True)

    path.write_bytes(
        (
            json.dumps(
                value,
                indent=2,
                ensure_ascii=False,
            ) + "\n"
        ).encode("utf-8")
    )


def compatible(version, facts):

    return [
        row for row in rows[version]
        if all(
            row.get(key) == value
            for key, value in facts.items()
        )
    ]


def reference_decision(version, facts):

    matched = compatible(version, facts)

    labels = {r["outcome"] for r in matched}

    if not labels:
        return "ABSTAIN"

    if len(labels) == 1:
        return next(iter(labels))

    return "ASK"


# --------------------------------------------------
# 1. BUILD QUERY SET
# --------------------------------------------------

queries = []

for version in versions:

    configurations = []

    for context in contexts:
        configurations.append(
            ("complete", context)
        )

    for table in tables:
        configurations.append((
            "operation_missing",
            {"table_type": table},
        ))

    for operation in operations:
        configurations.append((
            "table_type_missing",
            {"operation": operation},
        ))

    configurations.append(
        ("both_missing", {})
    )

    for category, facts in configurations:

        queries.append({
            "id": f"E045-{len(queries)+1:03d}",
            "version": version,
            "facts": facts,
            "category": category,
            "reference": reference_decision(
                version, facts
            ),
        })

assert len(queries) == 36

dataset = {
    "experiment_id": "E045",
    "scope": "Controlled reasoning over E043 observations",
    "observation_sha256": hashlib.sha256(
        SOURCE.read_bytes()
    ).hexdigest(),
    "model": model,
    "queries": queries,
}

write_json(
    ROOT / "datasets/e045_sqlite_queries.json",
    dataset,
)

# --------------------------------------------------
# 2. DETERMINISTIC BASELINES
# --------------------------------------------------

def unconditional(query):

    return "SUPPORTED"


def static_contextual(query):

    # The latest observed version is applied to all
    # historical queries. Temporal adaptation is absent.

    return reference_decision(
        versions[-1],
        query["facts"],
    )


def normalize(result):

    if result.get("status") == "ASK":
        return "ASK"

    candidate = result.get("candidate")

    if candidate in {
        "SUPPORTED",
        "UNSUPPORTED",
    }:
        return candidate

    return "ABSTAIN"


# --------------------------------------------------
# 3. EXECUTE ACTUAL WHATChanged ENGINE
# --------------------------------------------------

predictions = []

with TemporaryDirectory(
    prefix="zenith_e045_"
) as directory:

    service = PersistentKnowledgeService(
        Path(directory) / "registry",
        evidence_directory=(
            Path(directory) / "evidence"
        ),
    )

    registered = service.register({
        "model": model,
    })

    model_id = registered["model_id"]

    for query in queries:

        start = time.perf_counter()

        response = service.analyze({
            "model_id": model_id,
            "version": query["version"],
            "facts": query["facts"],
        })

        elapsed = (
            time.perf_counter() - start
        ) * 1000

        assert response["registered_model_used"]
        assert response["model_id"] == model_id
        assert response["reasoning_executed"]

        assert (
            response["evidence_execution_gate"]["status"]
            == "NOT_APPLICABLE"
        )

        assert (
            response["multi_route_verification"]
            ["acceptance_authorized"]
            is False
        )

        predictions.append({
            **query,
            "B0_unconditional": unconditional(query),
            "B2_static": static_contextual(query),
            "M1_whatchanged": normalize(response),
            "M1_latency_ms": elapsed,
            "M1_response": response,
        })


# --------------------------------------------------
# 4. EVALUATION METRICS
# --------------------------------------------------

LABELS = [
    "SUPPORTED",
    "UNSUPPORTED",
    "ASK",
]


def metrics(records, system):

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

        precision = (
            tp / (tp + fp)
            if tp + fp else 0.0
        )

        recall = (
            tp / (tp + fn)
            if tp + fn else 0.0
        )

        f1 = (
            2 * precision * recall
            / (precision + recall)
            if precision + recall else 0.0
        )

        class_metrics[label] = {
            "precision": precision,
            "recall": recall,
            "f1": f1,
            "support": tp + fn,
        }

    return {
        "cases": total,
        "correct": correct,
        "accuracy": correct / total,
        "macro_f1": sum(
            c["f1"]
            for c in class_metrics.values()
        ) / len(LABELS),
        "answer_coverage": len(answered) / total,
        "selective_accuracy": (
            correct_answers / len(answered)
            if answered else None
        ),
        "incorrect_definitive_answers": (
            len(answered) - correct_answers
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
    }


systems = [
    "B0_unconditional",
    "B2_static",
    "M1_whatchanged",
]

summary = {
    system: metrics(predictions, system)
    for system in systems
}

summary["M1_whatchanged"]["mean_latency_ms"] = (
    sum(
        r["M1_latency_ms"]
        for r in predictions
    ) / len(predictions)
)

# --------------------------------------------------
# 5. TEMPORAL CHANGE DETECTION
# --------------------------------------------------

lookup = {
    (
        r["version"],
        json.dumps(r["facts"], sort_keys=True),
    ): r
    for r in predictions
}

temporal_cases = []

for before, after in zip(
    versions,
    versions[1:],
):

    for context in contexts:

        key = json.dumps(
            context,
            sort_keys=True,
        )

        old = lookup[(before, key)]
        new = lookup[(after, key)]

        record = {
            "before_version": before,
            "after_version": after,
            "facts": context,
            "reference_changed": (
                old["reference"]
                != new["reference"]
            ),
        }

        for system in systems:

            record[system] = (
                old[system] != new[system]
            )

        temporal_cases.append(record)

for system in systems:

    correct = sum(
        r[system] == r["reference_changed"]
        for r in temporal_cases
    )

    summary[system]["temporal_change_accuracy"] = (
        correct / len(temporal_cases)
    )

    summary[system]["temporal_changes_detected"] = sum(
        r[system] is True
        and r["reference_changed"] is True
        for r in temporal_cases
    )

    summary[system]["actual_temporal_changes"] = sum(
        r["reference_changed"]
        for r in temporal_cases
    )


# --------------------------------------------------
# 6. PREPARE QWEN BASELINE WITHOUT QUERY LABELS
# --------------------------------------------------

qwen_input = {
    "experiment_id": "E045",
    "model": "qwen3:8b",
    "instructions": (
        "Use only the supplied runtime observations. "
        "Return SUPPORTED when all compatible observations "
        "support the operation. Return UNSUPPORTED when "
        "all compatible observations reject it. "
        "Return ASK when compatible observations disagree. "
        "Return ABSTAIN if evidence is insufficient. "
        "Do not assume missing context values."
    ),
    "observations": [
        {
            "version": version,
            **row,
        }
        for version in versions
        for row in rows[version]
    ],
    "queries": [
        {
            key: value
            for key, value in query.items()
            if key != "reference"
        }
        for query in queries
    ],
}

write_json(
    ROOT / "datasets/e045_qwen_input.json",
    qwen_input,
)

# --------------------------------------------------
# 7. SAVE RESULTS
# --------------------------------------------------

output = {
    "experiment_id": "E045",
    "backend_checkpoint": (
        "a152074ca9b44e081d518fbd4399928cac2332a7"
    ),
    "execution_checkpoint": subprocess.check_output(
        ["git", "rev-parse", "HEAD"],
        text=True,
    ).strip(),
    "query_count": len(queries),
    "query_distribution": dict(
        Counter(q["category"] for q in queries)
    ),
    "reference_distribution": dict(
        Counter(q["reference"] for q in queries)
    ),
    "summary": summary,
    "temporal_cases": temporal_cases,
    "predictions": predictions,
    "qwen_baseline_status": "PENDING_EXECUTION",
    "limitations": [
        "Knowledge input and reference labels derive from E043.",
        "Not an independent held-out extraction benchmark.",
        "The unconditional baseline always predicts SUPPORTED.",
        "The static baseline uses the latest runtime observations.",
        "Contexts are weighted equally.",
        "Temporal change is measured across adjacent tested versions.",
        "The model uses legacy model-only execution.",
        "No factual acceptance is independently authorized.",
    ],
}

path = ROOT / "results/e045_deterministic_comparison.json"

write_json(path, output)

print("\n=== E045 QUERY DISTRIBUTION ===")
print(json.dumps(output["query_distribution"], indent=2))

print("\n=== REFERENCE DISTRIBUTION ===")
print(json.dumps(output["reference_distribution"], indent=2))

print("\n=== COMPARATIVE RESULTS ===")

for system, result in summary.items():

    print("\n", system)
    print("Accuracy:", round(result["accuracy"], 4))
    print("Macro-F1:", round(result["macro_f1"], 4))
    print("Coverage:", round(result["answer_coverage"], 4))
    print("Selective accuracy:", result["selective_accuracy"])
    print("Incorrect answers:", result["incorrect_definitive_answers"])
    print("Missed clarifications:", result["missed_required_clarifications"])
    print("Unnecessary clarifications:", result["unnecessary_clarifications"])
    print("Temporal accuracy:", result["temporal_change_accuracy"])
    print("Temporal changes detected:",
          result["temporal_changes_detected"],
          "/",
          result["actual_temporal_changes"])

print("\nResults:", path)
print("SHA256:", hashlib.sha256(path.read_bytes()).hexdigest())

print("\nQwen input prepared:")
print(ROOT / "datasets/e045_qwen_input.json")

print("\nE045 DETERMINISTIC EVALUATION COMPLETE")

