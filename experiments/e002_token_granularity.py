import json
from pathlib import Path

from atgr.knowledge import KnowledgeBase
from atgr.verification import SourceVerifier
from atgr.semantic import SemanticVerifier
from atgr.token_evidence import (
    TokenAwareEvidenceVerifier,
)

knowledge = KnowledgeBase(
    "knowledge/beijing_housing.json"
)

engine = TokenAwareEvidenceVerifier(
    SourceVerifier("beijing_evidence.json"),
    SemanticVerifier(threshold=0.80),
)

reports = []

for rule in knowledge.rules.values():

    result = engine.verify(
        rule.hypothesis,
        rule.evidence,
    )

    print("\n" + "=" * 60)
    print("RULE:", rule.rule_id)
    print("FINAL STATUS:", result["status"])

    for item in result["evaluations"]:

        print(json.dumps({
            "level": item["level"],
            "tokens": item["tokens"],
            "characters": item["characters"],
            "scores": item["semantic"].get(
                "scores", {}
            ),
            "status": item["semantic"]["status"],
        }, ensure_ascii=False, indent=2))

    print("SKIPPED:", result.get("skipped", []))

    if result["selected"]:

        print(
            "SELECTED:",
            result["selected"]["level"],
        )

        print(
            "SELECTED EVIDENCE:",
            result["selected"]["premise"],
        )

    reports.append({
        "rule_id": rule.rule_id,
        "result": result,
    })

Path(
    "experiments/e002_token_granularity.json"
).write_text(
    json.dumps(
        reports,
        ensure_ascii=False,
        indent=2,
    ),
    encoding="utf-8",
)

print("Experiment E002 saved.")
