import json
from pathlib import Path

from atgr.verification_gate import (
    VerificationGate,
)

gate = VerificationGate()

profiles = json.loads(
    Path(
        "experiments/e005_semantic_stability.json"
    ).read_text(encoding="utf-8-sig")
)

comparison = json.loads(
    Path(
        "experiments/e006_temporal_reducts.json"
    ).read_text(encoding="utf-8-sig")
)

results = {}

for profile in profiles:

    rule_id = profile["rule_id"]

    checks = {
        "mathematical_validity": "UNKNOWN",
        "source_integrity": "UNKNOWN",
        "semantic_support":
            gate.semantic_gate(profile),
        "contextual_applicability": "UNKNOWN",
        "evidential_completeness": "UNKNOWN",
    }

    results[rule_id] = gate.evaluate(checks)

results["question_elimination"] = (
    gate.question_elimination_gate(
        comparison,
        comparison["review_status"],
        scope_match=None,
    )
)

print(json.dumps(
    results,
    ensure_ascii=False,
    indent=2,
))

Path(
    "experiments/e007_verification_gate.json"
).write_text(
    json.dumps(results, indent=2),
    encoding="utf-8",
)

print("E007 completed.")
