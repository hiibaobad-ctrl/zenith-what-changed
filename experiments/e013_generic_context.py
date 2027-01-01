import json
from pathlib import Path
from itertools import product

from atgr.context_engine import ContextDecisionEngine


attributes = {
    "platform": ["A", "B"],
    "dependency": ["present", "absent"],
}

old_rows = []
new_rows = []

for platform, dependency in product(
    attributes["platform"],
    attributes["dependency"],
):

    context = {
        "platform": platform,
        "dependency": dependency,
    }

    old_rows.append({
        **context,
        "outcome": (
            "SUPPORTED"
            if platform == "A"
            and dependency == "present"
            else "UNSUPPORTED"
        ),
    })

    new_rows.append({
        **context,
        "outcome": (
            "SUPPORTED"
            if dependency == "present"
            else "UNSUPPORTED"
        ),
    })


engine = ContextDecisionEngine(
    attributes,
    {
        "v1": old_rows,
        "v2": new_rows,
    },
)

reports = {}

cases = [
    ("old_empty", "v1", {}),
    ("new_empty", "v2", {}),
    (
        "old_dependency_known",
        "v1",
        {"dependency": "present"},
    ),
    (
        "new_dependency_known",
        "v2",
        {"dependency": "present"},
    ),
    (
        "invalid_platform",
        "v2",
        {"platform": "C"},
    ),
]

for name, version, facts in cases:

    result = engine.analyze(version, facts)

    reports[name] = result

    print(json.dumps({
        "case": name,
        "status": result["status"],
        "candidate": result["candidate"],
        "missing_fields":
            result.get("missing_fields", []),
    }, indent=2))

reports["reduct_transition"] = (
    engine.compare_versions("v1", "v2")
)

print("\nTEMPORAL REDUCT TRANSITION")

print(json.dumps(
    reports["reduct_transition"],
    indent=2,
))

Path(
    "experiments/e013_generic_context.json"
).write_text(
    json.dumps(reports, indent=2),
    encoding="utf-8",
)

print("E013 completed.")
