import json
from pathlib import Path

from atgr.historical_reasoner import (
    HistoricalReasoner,
)

engine = HistoricalReasoner()

scope = {
    **engine.REQUIRED_SCOPE
}

cases = [
    ("old_zero", "2023-10-31", 0),
    ("old_one", "2023-10-31", 1),
    ("old_multiple", "2023-10-31", 2),
    ("old_unknown", "2023-10-31", None),
    ("new_zero", "2023-11-01", 0),
    ("new_one", "2023-11-01", 1),
    ("new_multiple", "2023-11-01", 2),
    ("new_unknown", "2023-11-01", None),
    ("outside_date", "2023-12-15", 1),
]

reports = []

for name, day, count in cases:

    result = engine.analyze({
        **scope,
        "application_date": day,
        "commercial_record_count": count,
    })

    reports.append({
        "case": name,
        "result": result,
    })

    print(json.dumps({
        "case": name,
        "status": result["status"],
        "candidate": result.get("candidate"),
        "missing_fields":
            result.get("missing_fields", []),
        "verification":
            result.get(
                "verification_gate", {}
            ).get("status"),
    }, indent=2))

Path(
    "experiments/e010_historical_reasoning.json"
).write_text(
    json.dumps(
        reports,
        ensure_ascii=False,
        indent=2,
    ),
    encoding="utf-8",
)

print("E010 completed.")
