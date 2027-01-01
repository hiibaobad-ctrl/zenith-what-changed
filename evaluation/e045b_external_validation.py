import hashlib
import json
import sqlite3
import subprocess
import sys

from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from datetime import datetime, timezone


ROOT = Path("evaluation")

FREEZE = ROOT / "results/e045b_prediction_freeze.json"
PREDICTIONS = ROOT / "results/e045b_frozen_predictions.json"

EXPECTED_FREEZE = (
    "a1d73815eed0c42db65a4f790b23d8936"
    "da136f242cb5a621af3631f976fd77b"
)

FREEZE_COMMIT = "81e2c64"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


assert sha(FREEZE) == EXPECTED_FREEZE

freeze = read_json(FREEZE)

for filename, expected in freeze["artifacts"].items():

    observed = sha(Path(filename))

    if observed != expected:
        raise RuntimeError(
            f"Frozen artifact modified: {filename}"
        )

subprocess.run(
    [
        "git", "merge-base", "--is-ancestor",
        FREEZE_COMMIT, "HEAD",
    ],
    check=True,
)

frozen = read_json(PREDICTIONS)

predictions = frozen["predictions"]

assert len(predictions) == 18

print("FROZEN PREDICTIONS VERIFIED")


# --------------------------------------------------
# 1. EXPERIMENTAL SQL SCHEMAS
# --------------------------------------------------

schemas = {
    "ordinary": [
        "CREATE TABLE t (id INTEGER, target TEXT);",
    ],

    "primary_key": [
        "CREATE TABLE t (id INTEGER, target TEXT PRIMARY KEY);",
    ],

    "unique": [
        "CREATE TABLE t (id INTEGER, target TEXT UNIQUE);",
    ],

    "indexed": [
        "CREATE TABLE t (id INTEGER, target TEXT);",
        "CREATE INDEX idx_target ON t(target);",
    ],

    "view_dependency": [
        "CREATE TABLE t (id INTEGER, target TEXT);",
        "CREATE VIEW v AS SELECT target FROM t;",
    ],

    "trigger_dependency": [
        "CREATE TABLE t (id INTEGER, target TEXT);",
        "CREATE TABLE audit_log (value TEXT);",
        (
            "CREATE TRIGGER trg AFTER INSERT ON t "
            "BEGIN INSERT INTO audit_log "
            "VALUES (NEW.target); END;"
        ),
    ],
}

ALTER = "ALTER TABLE t DROP COLUMN target;"

SCHEMA_QUERY = (
    "SELECT type, name, tbl_name, "
    "COALESCE(sql, '') "
    "FROM sqlite_master "
    "ORDER BY type, name;"
)

COLUMNS_QUERY = "PRAGMA table_info(t);"

INTEGRITY_QUERY = "PRAGMA integrity_check;"

DATA_QUERY = "SELECT id FROM t ORDER BY id;"


# --------------------------------------------------
# 2. RUNTIME DISCOVERY
# --------------------------------------------------

runtimes = {}

for version in ("3.34.1", "3.35.0"):

    directory = ROOT / "runtimes" / version

    executables = list(
        directory.rglob("sqlite3.exe")
    )

    if len(executables) != 1:
        raise RuntimeError(
            f"Unexpected executable count for {version}"
        )

    exe = executables[0].resolve()

    result = subprocess.run(
        [str(exe), "-version"],
        capture_output=True,
        text=True,
        check=True,
    )

    actual_version = result.stdout.split()[0]

    assert actual_version == version

    runtimes[version] = {
        "kind": "historical_cli",
        "path": exe,
        "version": actual_version,
        "sha256": sha(exe),
    }

assert sqlite3.sqlite_version == "3.45.1"

runtimes["3.45.1"] = {
    "kind": "python_embedded",
    "version": sqlite3.sqlite_version,
}

print("\nRUNTIMES VERIFIED")

for version, runtime in runtimes.items():
    print(version, runtime["kind"])


# --------------------------------------------------
# 3. REAL DATABASE EXECUTION
# --------------------------------------------------

def execute(runtime, database, sql):

    if runtime["kind"] == "historical_cli":

        result = subprocess.run(
            [
                str(runtime["path"]),
                "-batch",
                "-bail",
                "-noheader",
                "-separator",
                "|",
                str(database),
            ],
            input=sql,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=20,
        )

        return {
            "ok": result.returncode == 0,
            "output": result.stdout.strip(),
            "error": result.stderr.strip(),
            "returncode": result.returncode,
        }

    connection = sqlite3.connect(database)

    try:

        cursor = connection.execute(sql)

        rows = cursor.fetchall()

        connection.commit()

        output = "\n".join(
            "|".join(
                "" if value is None else str(value)
                for value in row
            )
            for row in rows
        )

        return {
            "ok": True,
            "output": output,
            "error": "",
            "returncode": 0,
        }

    except sqlite3.Error as error:

        connection.rollback()

        return {
            "ok": False,
            "output": "",
            "error": str(error),
            "returncode": 1,
        }

    finally:

        connection.close()


def inspect_database(runtime, database):

    queries = {
        "schema": SCHEMA_QUERY,
        "columns": COLUMNS_QUERY,
        "integrity": INTEGRITY_QUERY,
        "retained_data": DATA_QUERY,
    }

    state = {}

    for name, sql in queries.items():

        response = execute(
            runtime, database, sql
        )

        if not response["ok"]:
            raise RuntimeError(
                f"Inspection failed: {name}: "
                f"{response['error']}"
            )

        state[name] = response["output"]

    state["column_names"] = [
        line.split("|")[1]
        for line in state["columns"].splitlines()
        if line
    ]

    return state


def runtime_oracle(version, context):

    runtime = runtimes[version]

    with TemporaryDirectory(
        prefix="zenith_e045b_runtime_"
    ) as directory:

        database = Path(directory) / "test.sqlite"

        for statement in schemas[context]:

            setup = execute(
                runtime, database, statement
            )

            if not setup["ok"]:
                raise RuntimeError(
                    f"Schema setup failed: "
                    f"{version}/{context}: "
                    f"{setup['error']}"
                )

        for statement in [
            "INSERT INTO t VALUES (1, 'alpha');",
            "INSERT INTO t VALUES (2, 'beta');",
        ]:

            setup = execute(
                runtime, database, statement
            )

            if not setup["ok"]:
                raise RuntimeError(
                    f"Data setup failed: {setup['error']}"
                )

        before = inspect_database(
            runtime, database
        )

        assert "target" in before["column_names"]
        assert before["integrity"] == "ok"

        treatment = execute(
            runtime, database, ALTER
        )

        after = inspect_database(
            runtime, database
        )

        target_removed = (
            "target" not in after["column_names"]
        )

        schema_preserved = (
            before["schema"] == after["schema"]
            and before["columns"] == after["columns"]
        )

        retained_data_preserved = (
            before["retained_data"]
            == after["retained_data"]
        )

        integrity_pass = (
            after["integrity"] == "ok"
        )

        if treatment["ok"] and target_removed:

            outcome = "SUPPORTED"

        elif not treatment["ok"] and schema_preserved:

            outcome = "UNSUPPORTED"

        else:

            outcome = "UNEXPECTED_RUNTIME_BEHAVIOR"

        return {
            "version": version,
            "context": context,
            "runtime_kind": runtime["kind"],
            "observed_outcome": outcome,
            "statement": ALTER,
            "setup_schema": schemas[context],
            "before": before,
            "after": after,
            "execution": treatment,
            "target_removed": target_removed,
            "schema_preserved": schema_preserved,
            "retained_data_preserved": (
                retained_data_preserved
            ),
            "database_integrity_pass": integrity_pass,
        }


# --------------------------------------------------
# 4. COLLECT RUNTIME OUTCOMES FIRST
# --------------------------------------------------

observations = []

for version in runtimes:

    for context in schemas:

        record = runtime_oracle(
            version,
            context,
        )

        observations.append(record)

        print(
            "OBSERVED:",
            version,
            context,
            record["observed_outcome"],
            "| integrity:",
            record["database_integrity_pass"],
        )

assert len(observations) == 18

# Preserve observations separately before scoring.
observation_path = (
    ROOT / "results/e045b_runtime_observations.json"
)

observation_path.write_bytes(
    (
        json.dumps(
            observations,
            indent=2,
            ensure_ascii=False,
        ) + "\n"
    ).encode("utf-8")
)

observation_sha = sha(observation_path)


# --------------------------------------------------
# 5. COMPARE FROZEN PREDICTIONS WITH OBSERVATIONS
# --------------------------------------------------

reference = {
    (row["version"], row["context"]): row
    for row in observations
}

results = []

for prediction in predictions:

    key = (
        prediction["version"],
        prediction["context"],
    )

    observation = reference[key]

    predicted = prediction["prediction"]

    observed = observation["observed_outcome"]

    results.append({
        "id": prediction["id"],
        "version": prediction["version"],
        "context": prediction["context"],
        "predicted": predicted,
        "observed": observed,
        "correct": predicted == observed,
        "retained_data_preserved": (
            observation["retained_data_preserved"]
        ),
        "database_integrity_pass": (
            observation["database_integrity_pass"]
        ),
        "runtime_error": (
            observation["execution"]["error"]
        ),
    })


# --------------------------------------------------
# 6. CLASSIFICATION AND TEMPORAL METRICS
# --------------------------------------------------

labels = ["SUPPORTED", "UNSUPPORTED"]

class_metrics = {}

for label in labels:

    tp = sum(
        r["predicted"] == label
        and r["observed"] == label
        for r in results
    )

    fp = sum(
        r["predicted"] == label
        and r["observed"] != label
        for r in results
    )

    fn = sum(
        r["predicted"] != label
        and r["observed"] == label
        for r in results
    )

    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0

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

correct = sum(r["correct"] for r in results)

answered = [
    r for r in results
    if r["predicted"] in labels
]

temporal_cases = []

lookup = {
    (r["version"], r["context"]): r
    for r in results
}

versions = list(runtimes)

for old, new in zip(versions, versions[1:]):

    for context in schemas:

        before = lookup[(old, context)]
        after = lookup[(new, context)]

        observed_change = (
            before["observed"] != after["observed"]
        )

        predicted_change = (
            before["predicted"] != after["predicted"]
        )

        temporal_cases.append({
            "before_version": old,
            "after_version": new,
            "context": context,
            "observed_change": observed_change,
            "predicted_change": predicted_change,
            "correct": (
                observed_change == predicted_change
            ),
        })

summary = {
    "cases": len(results),
    "correct": correct,
    "accuracy": correct / len(results),
    "macro_f1": sum(
        v["f1"] for v in class_metrics.values()
    ) / len(labels),

    "answer_coverage": (
        len(answered) / len(results)
    ),

    "selective_accuracy": (
        sum(r["correct"] for r in answered)
        / len(answered)
        if answered else None
    ),

    "predicted_distribution": dict(
        Counter(r["predicted"] for r in results)
    ),

    "observed_distribution": dict(
        Counter(r["observed"] for r in results)
    ),

    "retained_data_preservation_passed": sum(
        r["retained_data_preserved"] for r in results
    ),

    "database_integrity_passed": sum(
        r["database_integrity_pass"] for r in results
    ),

    "temporal_accuracy": sum(
        r["correct"] for r in temporal_cases
    ) / len(temporal_cases),

    "actual_temporal_changes": sum(
        r["observed_change"] for r in temporal_cases
    ),

    "actual_temporal_changes_detected": sum(
        r["observed_change"]
        and r["predicted_change"]
        for r in temporal_cases
    ),

    "unexpected_runtime_outcomes": sum(
        r["observed"] == "UNEXPECTED_RUNTIME_BEHAVIOR"
        for r in results
    ),

    "class_metrics": class_metrics,
}

report = {
    "experiment_id": "E045B",

    "title": "Documentation-to-Execution Validation",

    "executed_at": datetime.now(
        timezone.utc
    ).isoformat(),

    "prediction_freeze_commit": FREEZE_COMMIT,

    "prediction_freeze_sha256": sha(FREEZE),

    "runtime_observation_sha256": observation_sha,

    "model_id": frozen["model_id"],

    "runtimes": {
        version: {
            key: value
            for key, value in runtime.items()
            if key != "path"
        }
        for version, runtime in runtimes.items()
    },

    "summary": summary,

    "temporal_cases": temporal_cases,

    "results": results,

    "disagreements": [
        r for r in results
        if not r["correct"]
    ],

    "limitations": [
        "Developer-designed same-domain evaluation.",
        "Predictions constructed from documentation summaries.",
        "Runtime observations not used during model construction.",
        "Predictions committed locally before runtime execution.",
        "No independently timestamped external preregistration.",
        "Highly imbalanced binary outcome distribution.",
        "Not an independent LLM extraction benchmark.",
        "Preservation check covers retained id values, "
        "not all possible database invariants.",
        "No generalization claim beyond tested contexts.",
    ],
}

output = ROOT / "results/e045b_external_validation.json"

output.write_bytes(
    (
        json.dumps(
            report,
            indent=2,
            ensure_ascii=False,
        ) + "\n"
    ).encode("utf-8")
)

print("\n=== E045B EXTERNAL VALIDATION ===")

print(json.dumps(summary, indent=2))

print("\n=== DISAGREEMENTS ===")

for disagreement in report["disagreements"]:
    print(json.dumps(disagreement, indent=2))

if not report["disagreements"]:
    print("None")

print("\nRuntime observations:", observation_path)
print("Observation SHA256:", observation_sha)
print("Evaluation report:", output)
print("Report SHA256:", sha(output))

print("\nE045B EXECUTION COMPLETE")
