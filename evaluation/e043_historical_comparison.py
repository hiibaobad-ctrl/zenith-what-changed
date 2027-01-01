import json
import hashlib
import sqlite3
import subprocess
import tempfile

from pathlib import Path
from datetime import datetime, timezone

ROOT = Path("evaluation")
RUNTIMES = ROOT / "runtimes"
OUTPUT = ROOT / "results/e043_historical_comparison.json"

VERSIONS = ["3.34.1", "3.35.0", "3.45.1"]

OPERATIONS = {
    "INSERT": "INSERT INTO demo VALUES (2, 'new')",
    "UPDATE": "UPDATE demo SET value='updated' WHERE id=1",
    "DELETE": "DELETE FROM demo WHERE id=1",
}

TABLES = {
    "ordinary": """
        CREATE TABLE demo(
            id INTEGER PRIMARY KEY,
            value TEXT
        );
        INSERT INTO demo VALUES (1, 'original');
    """,
    "virtual_fts5": """
        CREATE VIRTUAL TABLE demo USING fts5(
            id UNINDEXED,
            value
        );
        INSERT INTO demo(rowid,id,value)
        VALUES (1,1,'original');
    """,
}

def cli(exe, database, sql):
    return subprocess.run(
        [str(exe), "-batch", "-bail", str(database)],
        input=".headers off\n.mode list\n" + sql,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )

def initialize(exe, database, table_type):
    if exe is None:
        con = sqlite3.connect(str(database))
        try:
            con.executescript(TABLES[table_type])
        finally:
            con.close()
        return

    result = cli(exe, database, TABLES[table_type])

    if result.returncode != 0:
        raise RuntimeError(result.stderr or result.stdout)

def get_state(exe, database):
    query = """
    SELECT COALESCE(group_concat(item, '|'), 'EMPTY')
    FROM (
        SELECT CAST(rowid AS TEXT) || ':' || value AS item
        FROM demo ORDER BY rowid
    );
    """

    if exe is None:
        con = sqlite3.connect(str(database))
        try:
            return con.execute(query).fetchone()[0]
        finally:
            con.close()

    result = cli(exe, database, query)

    if result.returncode != 0:
        raise RuntimeError(result.stderr or result.stdout)

    return result.stdout.strip().splitlines()[-1]

def execute(exe, database, sql):
    if exe is None:
        con = sqlite3.connect(str(database))
        try:
            cursor = con.execute(sql)
            rows = cursor.fetchall()
            con.commit()
            return {
                "ok": True,
                "output": repr(rows),
                "error": None,
            }
        except sqlite3.Error as exc:
            con.rollback()
            return {
                "ok": False,
                "output": None,
                "error": str(exc),
            }
        finally:
            con.close()

    result = cli(exe, database, sql)

    ok = result.returncode == 0

    return {
        "ok": ok,
        "output": result.stdout.strip(),
        "error": result.stderr.strip() if not ok else None,
    }

def discover(version):
    matches = list(
        (RUNTIMES / version).rglob("sqlite3.exe")
    )

    if len(matches) != 1:
        raise RuntimeError(
            f"Expected one executable for {version}"
        )

    return matches[0]

records = []

for version in VERSIONS:

    if version == "3.45.1":
        exe = None
        actual_version = sqlite3.sqlite_version

        if actual_version != version:
            raise RuntimeError(
                f"Expected 3.45.1, found {actual_version}"
            )

        runtime_kind = "PYTHON_SQLITE_LIBRARY"
        runtime_hash = None

    else:
        exe = discover(version)

        result = subprocess.run(
            [str(exe), "-version"],
            capture_output=True,
            text=True,
        )

        actual_version = result.stdout.split()[0]

        if actual_version != version:
            raise RuntimeError(
                f"Version mismatch: {actual_version}"
            )

        runtime_kind = "STANDALONE_EXECUTABLE"
        runtime_hash = hashlib.sha256(
            exe.read_bytes()
        ).hexdigest()

    print(f"\n=== SQLITE {version} ===")

    for table_type in TABLES:

        for operation, sql in OPERATIONS.items():

            with tempfile.TemporaryDirectory() as temp:

                control_db = Path(temp) / "control.db"
                treatment_db = Path(temp) / "treatment.db"

                initialize(exe, control_db, table_type)
                initialize(exe, treatment_db, table_type)

                initial = get_state(exe, control_db)
                treatment_initial = get_state(
                    exe, treatment_db
                )

                if initial != treatment_initial:
                    raise RuntimeError("Initial state mismatch")

                control = execute(
                    exe, control_db, sql + ";"
                )

                treatment = execute(
                    exe, treatment_db,
                    sql + " RETURNING *;"
                )

                control_state = get_state(exe, control_db)
                treatment_state = get_state(
                    exe, treatment_db
                )

                if control["ok"] and treatment["ok"]:
                    invariant = (
                        treatment_state == control_state
                    )
                    invariant_type = "MATCHES_CONTROL"

                elif control["ok"] and not treatment["ok"]:
                    invariant = (
                        treatment_state == initial
                    )
                    invariant_type = "REJECTED_WITHOUT_MUTATION"

                else:
                    invariant = False
                    invariant_type = "CONTROL_FAILURE"

                record = {
                    "version": version,
                    "runtime_kind": runtime_kind,
                    "table_type": table_type,
                    "operation": operation,
                    "initial_state": initial,
                    "control": control,
                    "control_state": control_state,
                    "treatment": treatment,
                    "treatment_state": treatment_state,
                    "treatment_status": (
                        "SUPPORTED" if treatment["ok"]
                        else "REJECTED"
                    ),
                    "invariant_type": invariant_type,
                    "invariant_pass": invariant,
                }

                records.append(record)

                print(
                    f"{version} {table_type} {operation} | "
                    f"{record['treatment_status']} | "
                    f"{invariant_type} | "
                    f"{'PASS' if invariant else 'FAIL'}"
                )

report = {
    "experiment_id": "E043",
    "stage": "HISTORICAL_RUNTIME_COMPARISON",
    "timestamp": datetime.now(timezone.utc).isoformat(),
    "versions": VERSIONS,
    "case_count": len(records),
    "cases": records,
    "summary": {
        "supported": sum(
            r["treatment_status"] == "SUPPORTED"
            for r in records
        ),
        "rejected": sum(
            r["treatment_status"] == "REJECTED"
            for r in records
        ),
        "invariants_passed": sum(
            r["invariant_pass"] for r in records
        ),
        "invariants_failed": sum(
            not r["invariant_pass"] for r in records
        ),
    },
    "limitations": [
        "Only the tested SQLite versions and operations are covered.",
        "3.45.1 uses Python's linked SQLite library.",
        "Successful execution does not establish semantic correctness.",
        "Source integrity does not establish source authenticity."
    ]
}

OUTPUT.parent.mkdir(parents=True, exist_ok=True)

raw = json.dumps(
    report, indent=2, ensure_ascii=False
).encode("utf-8")

OUTPUT.write_bytes(raw)

print("\n=== E043 FINAL SUMMARY ===")
print(json.dumps(report["summary"], indent=2))
print("Cases:", len(records))
print("Report:", OUTPUT)
print("SHA256:", hashlib.sha256(raw).hexdigest())

if len(records) != 18:
    raise RuntimeError("Expected exactly 18 cases")

if report["summary"]["invariants_failed"] != 0:
    raise RuntimeError("Invariant failures detected")
