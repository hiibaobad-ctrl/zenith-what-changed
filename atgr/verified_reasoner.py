import json
from pathlib import Path

from atgr.temporal import TemporalEngine
from atgr.verification import SourceVerifier
from atgr.semantic import SemanticVerifier
from atgr.evidence_graph import (
    EvidenceGraph,
    EvidenceNode,
)


class VerifiedReasoner:

    def __init__(
        self,
        evidence_path="beijing_evidence.json",
        semantic_verifier=None,
    ):

        self.temporal = TemporalEngine(
            evidence_path
        )

        self.source = SourceVerifier(
            evidence_path
        )

        self.semantic = (
            semantic_verifier
            if semantic_verifier is not None
            else SemanticVerifier()
        )

    def verify(
        self,
        application_date,
        loan_type,
        household,
    ):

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

        candidate = self.temporal.evaluate(
            application_date,
            loan_type,
        )

        matched = candidate["matched_rules"]

        candidate_valid = (
            candidate["outcome"]
            not in (
                "unverified",
                "conflicting evidence",
            )
        )

        add(
            "candidate",
            "candidate",
            "Temporal candidate conclusion",
            "PASS" if candidate_valid else "UNKNOWN",
            metadata=candidate,
        )

        if matched != ["R003"]:

            add(
                "conclusion",
                "conclusion",
                "Independent rule verification pending",
                "UNKNOWN",
                ["candidate"],
            )

            return graph.report("conclusion")

        requirements = {
            "beijing_home_owned": False,
            "commercial_loan_history": True,
            "provident_fund_loan_history": False,
            "provident_fund_contributor": True,
        }

        fact_nodes = []

        for name, expected in requirements.items():

            actual = household.get(name)

            if actual is None:
                status = "UNKNOWN"

            elif type(actual) is not bool:
                raise ValueError(
                    f"Expected boolean for {name}"
                )

            elif actual == expected:
                status = "PASS"

            else:
                status = "FAIL"

            node_id = f"fact_{name}"

            add(
                node_id,
                "context",
                name,
                status,
                metadata={
                    "provided": actual,
                    "required": expected,
                    "provenance": "user_assertion",
                },
            )

            fact_nodes.append(node_id)

        add(
            "applicability",
            "context",
            "Necessary household conditions",
            "PASS",
            fact_nodes,
        )

        quote_nodes = []
        verified_quotes = []

        for index, excerpt in enumerate(
            candidate["evidence"]
        ):

            check = self.source.verify_quote(
                excerpt["source_id"],
                excerpt["quote"],
            )

            source_status = check["status"]

            if source_status == "QUOTE_MATCHED":
                status = "PASS"
                verified_quotes.append(
                    excerpt["quote"]
                )

            elif source_status == "QUOTE_NOT_FOUND":
                status = "FAIL"

            else:
                status = "UNKNOWN"

            node_id = f"quote_{index}"

            add(
                node_id,
                "source_evidence",
                "Source and quotation fidelity",
                status,
                metadata=check,
            )

            quote_nodes.append(node_id)

        hypothesis = (
            "自11月1日起，在北京市无房、"
            "有商业贷款记录、无公积金贷款记录的"
            "公积金缴存职工家庭，"
            "可执行首套住房公积金贷款政策。"
        )

        semantic_status = "UNKNOWN"
        semantic_result = {}

        if quote_nodes and (
            len(verified_quotes) == len(quote_nodes)
        ):

            try:
                semantic_result = self.semantic.verify(
                    "\n".join(verified_quotes),
                    hypothesis,
                )

                if semantic_result["status"] == (
                    "SEMANTIC_SUPPORT"
                ):
                    semantic_status = "PASS"

                elif semantic_result["status"] == (
                    "SEMANTIC_CONTRADICTION"
                ):
                    semantic_status = "FAIL"

            except Exception as exc:
                semantic_result = {
                    "error": str(exc)
                }

        add(
            "semantic_claim",
            "semantic",
            "Conditional policy claim",
            semantic_status,
            quote_nodes,
            semantic_result,
        )

        add(
            "temporal_scope",
            "temporal",
            "Application within encoded R003 interval",
            (
                "PASS"
                if (
                    "2023-11-01"
                    <= application_date
                    <= "2023-11-02"
                    and loan_type == "provident_fund"
                )
                else "FAIL"
            ),
            metadata={
                "scope": "bounded historical demo",
                "interval_review": "provisional",
            },
        )

        add(
            "logical_inference",
            "logic",
            "Conditional rule application",
            (
                "PASS"
                if candidate["outcome"]
                == "first-home treatment"
                else "FAIL"
            ),
            [
                "candidate",
                "applicability",
                "semantic_claim",
                "temporal_scope",
            ],
        )

        add(
            "independent_review",
            "review",
            "Independent legal and completeness review",
            "UNKNOWN",
        )

        add(
            "conclusion",
            "conclusion",
            candidate["outcome"],
            "PASS",
            [
                "logical_inference",
                "independent_review",
            ],
        )

        report = graph.report("conclusion")

        report["implemented_checks_status"] = (
            graph.evaluate()["logical_inference"]["status"]
        )

        report["verification_scope"] = (
            "Historical demonstration; "
            "user facts assumed as provided; "
            "independent review pending"
        )

        return report


if __name__ == "__main__":

    engine = VerifiedReasoner()

    household = {
        "beijing_home_owned": False,
        "commercial_loan_history": True,
        "provident_fund_loan_history": False,
        "provident_fund_contributor": True,
    }

    cases = {
        "complete_context": household,

        "missing_context": {
            **household,
            "beijing_home_owned": None,
        },

        "contradictory_context": {
            **household,
            "beijing_home_owned": True,
        },
    }

    results = {}

    for name, facts in cases.items():

        report = engine.verify(
            "2023-11-02",
            "provident_fund",
            facts,
        )

        results[name] = report

        print(json.dumps({
            "case": name,
            "implemented_checks_status": (
                report["implemented_checks_status"]
            ),
            "final_status": (
                report["conclusion"]["status"]
            ),
            "status_counts": report["status_counts"],
            "blocking_nodes": report["blocking_nodes"],
        }, ensure_ascii=False, indent=2))

    Path("experiments").mkdir(exist_ok=True)

    Path(
        "experiments/evidence_graph_demo.json"
    ).write_text(
        json.dumps(
            results,
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
