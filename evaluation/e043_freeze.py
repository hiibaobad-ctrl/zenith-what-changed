import json
import hashlib
import subprocess
import platform
import sys
import sqlite3

from pathlib import Path
from datetime import datetime, timezone

root = Path("evaluation")
report_path = root / "results/e043_historical_comparison.json"
runner_path = root / "e043_historical_comparison.py"
protocol_path = root / "protocols/e043_protocol.json"

raw = report_path.read_bytes()
report = json.loads(raw.decode("utf-8-sig"))

report_hash = hashlib.sha256(raw).hexdigest()

expected_hash = (
    "76127c998e47945cdc0d43d56b2dce"
    "428bd792634b3932c4b0b105a56c4ced7a"
)

if report_hash != expected_hash:
    raise RuntimeError("E043 report fingerprint mismatch")

expected = {
    (version, table, operation)
    for version in ("3.34.1", "3.35.0", "3.45.1")
    for table in ("ordinary", "virtual_fts5")
    for operation in ("INSERT", "UPDATE", "DELETE")
}

observed = {
    (r["version"], r["table_type"], r["operation"])
    for r in report["cases"]
}

if observed != expected:
    raise RuntimeError("Incomplete or duplicate case coverage")

for r in report["cases"]:

    if not r["control"]["ok"]:
        raise RuntimeError("Control execution failed")

    if r["control_state"] == r["initial_state"]:
        raise RuntimeError("Control did not change database state")

    if not r["invariant_pass"]:
        raise RuntimeError("Invariant failure")

    if r["treatment"]["ok"]:
        if r["treatment_state"] != r["control_state"]:
            raise RuntimeError("Supported execution mismatch")
    else:
        if r["treatment_state"] != r["initial_state"]:
            raise RuntimeError("Rejected operation mutated state")

versions = {}

for version in ("3.34.1", "3.35.0", "3.45.1"):
    cases = [r for r in report["cases"] if r["version"] == version]

    versions[version] = {
        "cases": len(cases),
        "supported": sum(
            r["treatment_status"] == "SUPPORTED"
            for r in cases
        ),
        "rejected": sum(
            r["treatment_status"] == "REJECTED"
            for r in cases
        ),
        "invariants_passed": sum(
            r["invariant_pass"] for r in cases
        ),
    }

def git_value(*args):
    result = subprocess.run(
        ["git", *args],
        capture_output=True,
        text=True
    )
    return result.stdout.strip() if result.returncode == 0 else None

record = {
    "experiment_id": "E043",
    "freeze_status": "VALIDATED",
    "frozen_at": datetime.now(timezone.utc).isoformat(),
    "report_path": str(report_path),
    "report_sha256": report_hash,
    "runner_sha256": hashlib.sha256(
        runner_path.read_bytes()
    ).hexdigest(),
    "protocol_sha256": (
        hashlib.sha256(protocol_path.read_bytes()).hexdigest()
        if protocol_path.exists() else None
    ),
    "case_count": len(report["cases"]),
    "summary": versions,
    "environment": {
        "platform": platform.platform(),
        "python": sys.version,
        "embedded_sqlite": sqlite3.sqlite_version,
    },
    "git": {
        "branch": git_value("branch", "--show-current"),
        "commit": git_value("rev-parse", "HEAD"),
    },
    "external_references": [
        "https://www.sqlite.org/lang_returning.html",
        "https://www.sqlite.org/releaselog/3_35_0.html"
    ],
    "limitations": [
        "Only three SQLite runtime versions were evaluated.",
        "3.45.1 used Python's linked SQLite library.",
        "Only the tested table types and operations are covered.",
        "Execution correctness does not establish factual correctness."
    ]
}

output = root / "results/e043_freeze_record.json"
output.write_text(
    json.dumps(record, indent=2, ensure_ascii=False),
    encoding="utf-8"
)

print("E043 FREEZE: PASS")
print("Cases:", record["case_count"])
print("Report SHA256:", report_hash)
print("Freeze record:", output)
print("Freeze SHA256:", hashlib.sha256(
    output.read_bytes()
).hexdigest())
