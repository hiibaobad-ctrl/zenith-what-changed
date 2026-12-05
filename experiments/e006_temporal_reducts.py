import json
from pathlib import Path

from atgr.reducts import RoughSetReductEngine
from atgr.decision_granules import (
    DecisionGranulator,
)

data = json.loads(
    Path(
        "knowledge/beijing_classification_table.json"
    ).read_text(encoding="utf-8-sig")
)

attributes = [
    "beijing_home_count",
    "provident_fund_record_count",
    "commercial_record_category",
]

old_rows = []
new_rows = []

for row in data["rows"]:

    context = {
        a: row[a]
        for a in attributes
    }

    old_rows.append({
        **context,
        "outcome": row["old_outcome"],
    })

    new_rows.append({
        **context,
        "outcome": row["new_outcome"],
    })

engine = RoughSetReductEngine()

comparison = engine.compare(
    old_rows,
    new_rows,
    attributes,
)

granulator = DecisionGranulator()

comparison["old_information_gain"] = {
    a: granulator.information_gain(
        old_rows, a
    )
    for a in attributes
}

comparison["new_information_gain"] = {
    a: granulator.information_gain(
        new_rows, a
    )
    for a in attributes
}

comparison["outcome_changes"] = sum(
    row["old_outcome"] != row["new_outcome"]
    for row in data["rows"]
)

comparison["scope"] = data["scope"]

comparison["review_status"] = (
    data["review_status"]
)

print(json.dumps(
    comparison,
    indent=2,
    ensure_ascii=False,
))

Path(
    "experiments/e006_temporal_reducts.json"
).write_text(
    json.dumps(
        comparison,
        indent=2,
        ensure_ascii=False,
    ),
    encoding="utf-8",
)

print("E006 completed.")
