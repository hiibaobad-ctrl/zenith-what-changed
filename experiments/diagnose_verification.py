import json
from pathlib import Path

from atgr.knowledge import KnowledgeBase
from atgr.generic_verifier import GenericVerifier
from atgr.verification import SourceVerifier
from atgr.semantic import SemanticVerifier

knowledge = KnowledgeBase(
    "knowledge/beijing_housing.json"
)

verifier = GenericVerifier(
    knowledge,
    SourceVerifier("beijing_evidence.json"),
    SemanticVerifier(),
)

household = {
    "beijing_home_owned": False,
    "commercial_loan_history": True,
    "provident_fund_loan_history": False,
    "provident_fund_contributor": True,
}

cases = [
    ("R001", "2023-09-15", "commercial"),
    ("R002", "2023-10-31", "provident_fund"),
    ("R003", "2023-11-01", "provident_fund"),
]

results = []

for rule_id, day, loan in cases:

    rule = knowledge.rules[rule_id]

    facts = {
        **household,
        "application_date": day,
        "loan_type": loan,
    }

    report = verifier.verify_rule(rule, facts)

    print("\n" + "=" * 60)
    print("RULE:", rule_id)
    print("HYPOTHESIS:", rule.hypothesis)
    print("QUESTION MARK COUNT:", rule.hypothesis.count("?"))

    print("APPLICABILITY:",
          report["applicability"]["applicability"])

    print("INFERENCE:",
          report["implemented_checks_status"])

    for node in report["nodes"]:

        print(
            node["node_id"],
            "| LOCAL:", node["local_status"],
            "| FINAL:", node["status"],
        )

        if node["node_type"] in (
            "evidence",
            "semantic",
        ):
            print(json.dumps(
                node["metadata"],
                ensure_ascii=False,
                indent=2,
            ))

    results.append(report)

Path("experiments").mkdir(exist_ok=True)

Path("experiments/verification_diagnostic.json").write_text(
    json.dumps(results, ensure_ascii=False, indent=2),
    encoding="utf-8",
)

print("\nDiagnostic report saved.")
