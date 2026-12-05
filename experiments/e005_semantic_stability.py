import json
from pathlib import Path

from atgr.semantic_stability import (
    SemanticStabilityProfiler,
)

data = json.loads(
    Path(
        "experiments/e002_token_granularity.json"
    ).read_text(encoding="utf-8-sig")
)

profiler = SemanticStabilityProfiler()

reports = []

for record in data:

    result = record["result"]

    profile = profiler.evaluate(
        result["evaluations"],
        skipped=len(result.get("skipped", [])),
    )

    report = {
        "rule_id": record["rule_id"],
        **profile,
    }

    reports.append(report)

    print(json.dumps(
        report,
        ensure_ascii=False,
        indent=2,
    ))

Path(
    "experiments/e005_semantic_stability.json"
).write_text(
    json.dumps(reports, indent=2),
    encoding="utf-8",
)

print("E005 completed.")
