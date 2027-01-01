import json
from pathlib import Path

from atgr.context_engine import ContextDecisionEngine

data = json.loads(
    Path("knowledge/python_asyncio.json").read_text(
        encoding="utf-8-sig"
    )
)

engine = ContextDecisionEngine(
    data["attributes"],
    data["versions"],
    admissible=data["admissible"],
)

cases = [
    ("old_default", "3.7", {
        "event_loop": "default"
    }),
    ("new_default", "3.11", {
        "event_loop": "default"
    }),
    ("old_windows", "3.7", {
        "platform": "windows",
        "event_loop": "default"
    }),
    ("new_windows", "3.11", {
        "platform": "windows",
        "event_loop": "default"
    }),
    ("new_explicit_selector", "3.11", {
        "platform": "windows",
        "event_loop": "selector"
    }),
    ("inadmissible_context", "3.11", {
        "platform": "linux",
        "event_loop": "proactor"
    }),
    ("unknown_version", "9.9", {}),
]

reports = {}

for name, version, facts in cases:

    result = engine.analyze(version, facts)

    reports[name] = result

    print(json.dumps({
        "case": name,
        "status": result["status"],
        "candidate": result["candidate"],
        "missing_fields": result.get(
            "missing_fields", []
        ),
    }, indent=2))

reports["reduct_transition"] = (
    engine.compare_versions("3.7", "3.11")
)

print("\nREDUCT TRANSITION")

print(json.dumps(
    reports["reduct_transition"],
    indent=2
))

Path(
    "experiments/e014_software_reasoning.json"
).write_text(
    json.dumps(reports, indent=2),
    encoding="utf-8",
)

print("E014 completed.")
