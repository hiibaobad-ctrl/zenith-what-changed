import json

from atgr.knowledge import KnowledgeBase
from atgr.evidence_graph import (
    EvidenceGraph,
    EvidenceNode,
)


class GenericVerifier:

    def __init__(
        self,
        knowledge,
        source_verifier,
        semantic_verifier,
    ):

        self.knowledge = knowledge
        self.source = source_verifier
        self.semantic = semantic_verifier

        self.semantic_cache = {}

    def verify_rule(self, rule, facts):

        graph = EvidenceGraph()

        def add(
            node_id,
            node_type,
            description,
            status,
            dependencies=None,
            metadata=None,
        ):

            graph.add_node(
                EvidenceNode(
                    node_id=node_id,
                    node_type=node_type,
                    description=description,
                    local_status=status,
                    dependencies=dependencies or [],
                    metadata=metadata or {},
                )
            )

        applicability = rule.applicability(facts)

        fact_nodes = []

        mapping = {
            "TRUE": "PASS",
            "FALSE": "FAIL",
            "UNKNOWN": "UNKNOWN",
        }

        for index, check in enumerate(
            applicability["conditions"]
        ):

            node_id = f"condition_{index}"

            add(
                node_id,
                "applicability",
                check["field"],
                mapping[check["status"]],
                metadata={
                    **check,
                    "provenance": "user_assertion",
                },
            )

            fact_nodes.append(node_id)

        add(
            "applicability",
            "context",
            "All necessary conditions",
            "PASS",
            fact_nodes,
        )

        quote_nodes = []
        verified_quotes = []
        source_hashes = []

        for index, excerpt in enumerate(rule.evidence):

            node_id = f"evidence_{index}"

            try:
                check = self.source.verify_quote(
                    excerpt["source_id"],
                    excerpt["quote"],
                )

            except Exception as exc:

                check = {
                    "status": "SOURCE_UNAVAILABLE",
                    "error": str(exc),
                }

            status = {
                "QUOTE_MATCHED": "PASS",
                "QUOTE_NOT_FOUND": "FAIL",
                "INVALID_QUOTE": "FAIL",
            }.get(check["status"], "UNKNOWN")

            if status == "PASS":

                verified_quotes.append(
                    excerpt["quote"]
                )

                source_hashes.append(
                    check.get("source_hash")
                )

            add(
                node_id,
                "evidence",
                "Source quotation fidelity",
                status,
                metadata=check,
            )

            quote_nodes.append(node_id)

        semantic_result = {}
        semantic_status = "UNKNOWN"

        if (
            verified_quotes
            and len(verified_quotes) == len(quote_nodes)
        ):

            premise = "\n".join(verified_quotes)

            key = (
                premise,
                rule.hypothesis,
                tuple(source_hashes),
            )

            try:

                if key not in self.semantic_cache:

                    self.semantic_cache[key] = (
                        self.semantic.verify(
                            premise,
                            rule.hypothesis,
                        )
                    )

                semantic_result = (
                    self.semantic_cache[key]
                )

                semantic_status = {
                    "SEMANTIC_SUPPORT": "PASS",
                    "SEMANTIC_CONTRADICTION": "FAIL",
                }.get(
                    semantic_result["status"],
                    "UNKNOWN",
                )

            except Exception as exc:

                semantic_result = {
                    "error": str(exc)
                }

        add(
            "semantic",
            "semantic",
            rule.hypothesis,
            semantic_status,
            quote_nodes,
            semantic_result,
        )

        add(
            "inference",
            "logic",
            rule.conclusion,
            "PASS",
            [
                "applicability",
                "semantic",
            ],
        )

        add(
            "independent_review",
            "review",
            "Rule and temporal scope review",
            "UNKNOWN",
            metadata=rule.provenance,
        )

        add(
            "conclusion",
            "conclusion",
            rule.conclusion,
            "PASS",
            [
                "inference",
                "independent_review",
            ],
        )

        report = graph.report("conclusion")

        report["rule_id"] = rule.rule_id

        report["applicability"] = applicability

        report["implemented_checks_status"] = (
            graph.evaluate()["inference"]["status"]
        )

        return report

    def analyze(self, facts, domain=None):

        reports = []

        for rule in self.knowledge.rules.values():

            if domain and rule.domain != domain:
                continue

            reports.append(
                self.verify_rule(rule, facts)
            )

        supported = sorted({
            report["conclusion"]["description"]
            for report in reports
            if report["implemented_checks_status"]
            == "PASS"
        })

        unresolved = [
            report for report in reports
            if report["applicability"]["applicability"]
            != "FALSE"
            and report["implemented_checks_status"]
            == "UNKNOWN"
        ]

        missing = sorted({
            field
            for report in unresolved
            for field in report["applicability"]
                ["missing_facts"]
        })

        if len(supported) > 1:

            status = "CONFLICT"

        elif unresolved:

            status = (
                "ASK"
                if missing
                else "VERIFICATION_INCOMPLETE"
            )

        elif len(supported) == 1:

            status = "IMPLEMENTED_CHECKS_PASSED"

        else:

            status = "ABSTAIN"

        return {
            "status": status,
            "supported_candidates": supported,
            "missing_facts": missing,
            "rules_evaluated": len(reports),
            "independent_review": "PENDING",
            "reports": reports,
        }


if __name__ == "__main__":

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
        ("2023-09-15", "commercial"),
        ("2023-10-31", "provident_fund"),
        ("2023-11-01", "provident_fund"),
        ("2023-12-15", "provident_fund"),
    ]

    for day, loan in cases:

        facts = {
            **household,
            "application_date": day,
            "loan_type": loan,
        }

        result = verifier.analyze(
            facts,
            "beijing_housing",
        )

        print(json.dumps({
            "date": day,
            "loan": loan,
            "status": result["status"],
            "candidates": result["supported_candidates"],
            "rules_evaluated": result["rules_evaluated"],
            "rule_checks": [
                {
                    "rule": r["rule_id"],
                    "applicability": r["applicability"]
                        ["applicability"],
                    "verification":
                        r["implemented_checks_status"],
                }
                for r in result["reports"]
            ],
        }, ensure_ascii=False, indent=2))
