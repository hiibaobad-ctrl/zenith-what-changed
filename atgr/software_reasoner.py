from atgr.binding_integrity import canonical_digest, verify_snapshot, BindingIntegrityError

from atgr.runtime_integrity import RuntimeEvidenceIntegrity

import json

from pathlib import Path
from copy import deepcopy

from atgr.context_engine import ContextDecisionEngine
from atgr.evidence_graph import EvidenceGraph, EvidenceNode


class SoftwareReasoner:

    DOMAIN = "python_asyncio"

    CLAIM_ID = "ASYNCIO_SUBPROCESS_SUPPORT"

    def __init__(self):

        self.knowledge = json.loads(
            Path(
                "knowledge/python_asyncio.json"
            ).read_text(encoding="utf-8-sig")
        )

        self.core = ContextDecisionEngine(
            self.knowledge["attributes"],
            self.knowledge["versions"],
            admissible=self.knowledge["admissible"],
        )

        path = Path(
            "knowledge/python_asyncio_runtime_observation.json"
        )

        self.runtime, self.runtime_integrity = (
            RuntimeEvidenceIntegrity().load()
        )

        self._runtime_digest = canonical_digest(
            self.runtime
        )

    def runtime_check(self, version, contexts):

        verify_snapshot(
            self.runtime,
            self._runtime_digest,
        )


        observations = []

        if self.runtime:

            observed_version = ".".join(
                self.runtime["python_version"].split(".")[:2]
            )

            observed_platform = (
                self.runtime["platform"].lower()
            )

            if version == observed_version:

                for context in contexts:

                    if context["platform"] != observed_platform:
                        continue

                    for probe in self.runtime["results"]:

                        if probe["event_loop"] != context["event_loop"]:
                            continue

                        observed = probe["outcome"]

                        if observed == "UNRESOLVED":
                            status = "UNKNOWN"

                        elif observed == context["outcome"]:
                            status = "PASS"

                        else:
                            status = "FAIL"

                        observations.append({
                            "context": context,
                            "expected": context["outcome"],
                            "observed": observed,
                            "status": status,
                            "python_version":
                                self.runtime["python_version"],
                            "platform":
                                self.runtime["platform"],
                        })

        passed = sum(
            item["status"] == "PASS"
            for item in observations
        )

        failed = sum(
            item["status"] == "FAIL"
            for item in observations
        )

        coverage = (
            passed / len(contexts)
            if contexts else 0.0
        )

        if failed:
            status = "RUNTIME_DISAGREEMENT"

        elif passed and coverage == 1.0:
            status = "ALL_MODELED_CONTEXTS_OBSERVED"

        elif passed:
            status = "PARTIAL_RUNTIME_SUPPORT"

        else:
            status = "RUNTIME_NOT_OBSERVED"

        return {
            "status": status,
            "matched_contexts": passed,
            "disagreements": failed,
            "coverage": coverage,
            "observations": observations,
            "provenance": "Recorded local runtime experiment",
        }

    def analyze(self, version, facts):

        try:
            verify_snapshot(
                self.runtime,
                self._runtime_digest,
            )

        except BindingIntegrityError:
            return {
                "status": "INTEGRITY_FAILURE",
                "domain": self.DOMAIN,
                "candidate": None,
            }


        result = self.core.analyze(version, facts)

        result["domain"] = self.DOMAIN
        result["claim_id"] = self.CLAIM_ID

        if "compatible_contexts" not in result:
            return result

        runtime = self.runtime_check(
            version,
            result["compatible_contexts"],
        )

        result["runtime_evidence"] = runtime
        result["documentary_sources"] = (
            self.knowledge["sources"]
        )

        result["verification_gate"] = {
            "status": "INCOMPLETE",
            "all_checks_passed": False,
            "documentary_interpretation": "MANUALLY_ENCODED",
            "runtime_status": runtime["status"],
        }

        if runtime["disagreements"]:

            result["status"] = "EVIDENCE_CONFLICT"
            result["candidate"] = None

        if result["candidate"] is not None:

            graph = EvidenceGraph()

            graph.add_node(EvidenceNode(
                node_id="context",
                node_type="context",
                description="Compatible software context",
                local_status="PASS",
                metadata={
                    "facts": facts,
                    "version": version,
                },
            ))

            graph.add_node(EvidenceNode(
                node_id="documentary_model",
                node_type="evidence",
                description="Documentation-derived knowledge",
                local_status="UNKNOWN",
                metadata={
                    "sources": self.knowledge["sources"]
                },
            ))

            graph.add_node(EvidenceNode(
                node_id="runtime",
                node_type="empirical_evidence",
                description="Recorded runtime observations",
                local_status=(
                    "PASS"
                    if runtime["coverage"] == 1.0
                    else "UNKNOWN"
                ),
                metadata=runtime,
            ))

            graph.add_node(EvidenceNode(
                node_id="candidate",
                node_type="inference",
                description=result["candidate"],
                local_status="PASS",
                dependencies=["context"],
            ))

            graph.add_node(EvidenceNode(
                node_id="conclusion",
                node_type="conclusion",
                description=result["candidate"],
                local_status="PASS",
                dependencies=[
                    "candidate",
                    "documentary_model",
                    "runtime",
                ],
            ))

            result["evidence_graph"] = (
                graph.report("conclusion")
            )

        return deepcopy(result)

    def compare(self, before_version, after_version, facts):

        before = self.analyze(before_version, facts)
        after = self.analyze(after_version, facts)

        transition = self.core.compare_versions(
            before_version,
            after_version,
        )

        old = before.get("candidate")
        new = after.get("candidate")

        comparable = old is not None and new is not None

        return {
            "status": (
                "MODEL_COMPARISON_AVAILABLE"
                if comparable
                else "COMPARISON_INCOMPLETE"
            ),
            "domain": self.DOMAIN,
            "before": before,
            "after": after,
            "outcome_changed": (
                old != new if comparable else None
            ),
            "lost_core_attributes":
                transition["lost_core_attributes"],
            "temporal_reducts": transition,
            "model_removed_questions": sorted(
                set(before.get("missing_fields", []))
                - set(after.get("missing_fields", []))
            ),
            "operational_question_elimination": False,
            "review_status": "PENDING",
        }
