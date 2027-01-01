from atgr.context_engine import ContextDecisionEngine

from atgr.binding_integrity import (
    validate_binding,
    canonical_digest,
    verify_snapshot,
)

from atgr.structural_binding import (
    StructuralPolicyBinder,
)

from atgr.decision_granules import (
    DecisionGranulator,
)

from atgr.reducts import (
    RoughSetReductEngine,
)

from atgr.verification_gate import (
    VerificationGate,
)

from atgr.evidence_graph import (
    EvidenceGraph,
    EvidenceNode,
)


class HistoricalReasoner:

    REQUIRED_SCOPE = {
        "beijing_home_count": 0,
        "provident_fund_record_count": 0,
        "other_conditions_satisfied": True,
        "transitional_exception": False,
        "administrative_scope":
            "standard_beijing_center",
    }

    DATES = (
        "2023-10-31",
        "2023-11-01",
    )

    def __init__(self, bindings=None):

        reference = StructuralPolicyBinder().build()

        proposed = (
            reference if bindings is None
            else bindings
        )

        validation = validate_binding(
            proposed,
            reference,
        )

        self.bindings = validation["snapshot"]

        self.binding_digest = validation["sha256"]

        self.granulator = DecisionGranulator()
        self.reducts = RoughSetReductEngine()
        self.gate = VerificationGate()

        self.old_rows = [
            {
                "commercial_record_category":
                    item["category"],
                "outcome": item["outcome"],
            }
            for item in self.bindings["old_bindings"]
        ]

        self.new_rows = [
            {
                **row,
                "outcome": "FIRST_HOME",
            }
            for row in self.old_rows
        ]

        categories = [
            row["commercial_record_category"]
            for row in self.old_rows
        ]

        if sorted(categories) != ["0", "1", "2_PLUS"]:
            raise ValueError(
                "Incomplete context categories"
            )

        self._snapshot_digest = canonical_digest(
            self._reasoning_snapshot()
        )

    def _reasoning_snapshot(self):

        return {
            "bindings": self.bindings,
            "old_rows": self.old_rows,
            "new_rows": self.new_rows,
        }

    def _assert_integrity(self):

        verify_snapshot(
            self._reasoning_snapshot(),
            self._snapshot_digest,
        )

    def _context_core(self):

        return ContextDecisionEngine(
            attributes={
                "commercial_record_category": [
                    "0", "1", "2_PLUS"
                ]
            },
            versions={
                self.DATES[0]: self.old_rows,
                self.DATES[1]: self.new_rows,
            },
        )

    def compare(self):

        self._assert_integrity()

        return self._context_core().compare_versions(
            self.DATES[0],
            self.DATES[1],
        )

    def analyze(self, facts):

        self._assert_integrity()

        if not isinstance(facts, dict):
            raise ValueError("Facts must be an object")

        missing = []
        incompatible = []

        for field, expected in self.REQUIRED_SCOPE.items():

            actual = facts.get(field)

            if actual is None:
                missing.append(field)

            elif (
                type(actual) is not type(expected)
                or actual != expected
            ):
                incompatible.append(field)

        if incompatible:
            return {
                "status": "OUTSIDE_MODELED_SCOPE",
                "candidate": None,
                "incompatible_fields": incompatible,
            }

        if missing:
            return {
                "status": "ASK",
                "candidate": None,
                "missing_fields": missing,
            }

        day = facts.get("application_date")

        if day is None:
            return {
                "status": "ASK",
                "candidate": None,
                "missing_fields": ["application_date"],
            }

        if day not in self.DATES:
            return {
                "status": "OUTSIDE_MODELED_DATES",
                "candidate": None,
            }

        count = facts.get("commercial_record_count")

        if count is not None:

            if type(count) is not int or count < 0:
                return {
                    "status": "INVALID_CONTEXT",
                    "candidate": None,
                }

            category = (
                str(count)
                if count < 2
                else "2_PLUS"
            )

        else:
            category = None

        generic_result = self._context_core().analyze(
            day,
            {
                "commercial_record_category": category,
            },
        )

        granule = generic_result["compatible_contexts"]
        refinement = generic_result["refinement"]

        if refinement["status"] != "DECISION_PRESERVING":

            return {
                "status": "ASK",
                "candidate": None,
                "missing_fields": [
                    "commercial_record_count"
                ],
                "refinement": refinement,
            }

        outcome = refinement[
            "inspection"
        ]["known_outcomes"][0]

        structural_pass = (
            self.bindings["status"]
            == "STRUCTURAL_BINDINGS_MATCHED"
        )

        evidence = (
            [
                item
                for item in self.bindings["old_bindings"]
                if item["category"] == category
            ]
            if day == self.DATES[0]
            else [self.bindings["new_evidence"]]
        )

        graph = EvidenceGraph()

        graph.add_node(EvidenceNode(
            node_id="structural_evidence",
            node_type="evidence",
            description="Source structure and anchors",
            local_status=(
                "PASS" if structural_pass else "UNKNOWN"
            ),
            metadata={"evidence": evidence},
        ))

        graph.add_node(EvidenceNode(
            node_id="scope",
            node_type="context",
            description="User-declared historical scope",
            local_status="UNKNOWN",
            metadata={
                "provenance": "user_assertion",
                "model_scope_match": True,
                "independently_verified": False,
            },
        ))

        graph.add_node(EvidenceNode(
            node_id="granulation",
            node_type="mathematics",
            description="Decision-preserving granule",
            local_status="PASS",
            metadata=refinement,
        ))

        graph.add_node(EvidenceNode(
            node_id="candidate",
            node_type="inference",
            description=outcome,
            local_status="PASS",
            dependencies=[
                "structural_evidence",
                "scope",
                "granulation",
            ],
        ))

        graph.add_node(EvidenceNode(
            node_id="independent_review",
            node_type="review",
            description="Interpretation review pending",
            local_status="UNKNOWN",
        ))

        graph.add_node(EvidenceNode(
            node_id="conclusion",
            node_type="conclusion",
            description=outcome,
            local_status="PASS",
            dependencies=[
                "candidate",
                "independent_review",
            ],
        ))

        comparison = self.compare()

        gate_result = self.gate.evaluate({
            "mathematical_validity": "PASS",
            "source_integrity": "UNKNOWN",
            "semantic_support": "UNKNOWN",
            "contextual_applicability": "UNKNOWN",
            "evidential_completeness": "UNKNOWN",
        })

        question_gate = (
            self.gate.question_elimination_gate(
                comparison,
                self.bindings["review_status"],
                scope_match=None,
            )
        )

        return {
            "status": (
                "MODEL_SUPPORTED_CANDIDATE"
                if structural_pass
                else "VERIFICATION_INCOMPLETE"
            ),
            "candidate": (
                outcome if structural_pass else None
            ),
            "classification_only": True,
            "candidate_is_conditional": True,
            "model_scope_match": True,
            "independent_review_authenticated": False,
            "factual_acceptance_authorized": False,
            "acceptance_authorized": False,
            "modeled_scope": dict(self.REQUIRED_SCOPE),
            "source_text_sha256": (
                self.bindings["old_text_sha256"]
                if day == self.DATES[0]
                else self.bindings["new_evidence"]["source_hash"]
            ),
            "application_date": day,
            "compatible_contexts": granule,
            "refinement": refinement,
            "temporal_reducts": comparison,
            "verification_gate": gate_result,
            "question_elimination": question_gate,
            "evidence_graph": graph.report("conclusion"),
            "review_status":
                self.bindings["review_status"],
        }
