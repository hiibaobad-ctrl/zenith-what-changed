import json
from pathlib import Path

from atgr.knowledge import KnowledgeBase
from atgr.verification import SourceVerifier
from atgr.semantic import SemanticVerifier
from atgr.evidence_granulation import (
    AdaptiveEvidenceVerifier,
)


knowledge = KnowledgeBase(
    "knowledge/beijing_housing.json"
)

semantic = SemanticVerifier(
    threshold=0.80,
)

engine = AdaptiveEvidenceVerifier(
    SourceVerifier("beijing_evidence.json"),
    semantic,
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

        prediction = item["semantic"]

        print(json.dumps({
            "level": item["level"],
            "characters": item["characters"],
            "prediction": prediction.get(
                "prediction"
            ),
            "scores": prediction.get(
                "scores", {}
            ),
            "status": prediction["status"],
        }, ensure_ascii=False, indent=2))

    if result["selected"]:

        print(
            "SELECTED GRANULE:",
            result["selected"]["level"],
        )

    reports.append({
        "rule_id": rule.rule_id,
        "hypothesis": rule.hypothesis,
        "result": result,
    })

Path("experiments").mkdir(exist_ok=True)

Path(
    "experiments/e001_evidence_granularity.json"
).write_text(
    json.dumps(
        reports,
        ensure_ascii=False,
        indent=2,
    ),
    encoding="utf-8",
)

print("\nExperiment E001 saved.")
