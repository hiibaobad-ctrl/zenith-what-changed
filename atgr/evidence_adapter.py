from copy import deepcopy

from atgr.semantic_catalogue import SemanticCatalogue

from atgr.verification_router import VerificationRouter


class EvidenceAdapter:

    def __init__(self):
        self.router = VerificationRouter()

    @staticmethod
    def route(status="UNKNOWN", contradiction=False, **metadata):

        return {
            "applicable": True,
            "status": status,
            "contradiction": contradiction,
            **metadata,
        }

    @staticmethod
    def graph_node(result, node_id):

        graph = result.get("evidence_graph", {})

        for node in graph.get("nodes", []):

            if node.get("node_id") == node_id:
                return node

        return {}

    def evaluate(self, domain, result):

        result = deepcopy(result)

        inspection = (
            result.get("refinement", {})
            .get("inspection", {})
        )

        common = {
            name: "UNKNOWN"
            for name in self.router.COMMON_CHECKS
        }

        routes = {}

        candidate = result.get("candidate")

        if (
            candidate is not None
            and inspection.get("decision_preserving") is True
            and inspection.get("known_outcomes") == [candidate]
            and inspection.get("unresolved") is False
        ):
            common["mathematical_validity"] = "PASS"

        if (
            candidate is not None
            and result.get("compatible_contexts")
            and result.get("status") == "MODEL_SUPPORTED_CANDIDATE"
        ):
            common["contextual_applicability"] = "PASS"

        if result.get("status") == "INTEGRITY_FAILURE":
            common["source_integrity"] = "FAIL"

        if result.get("status") in (
            "INVALID_CONTEXT",
            "OUTSIDE_MODELED_CONTEXT",
            "OUTSIDE_MODELED_SCOPE",
            "OUTSIDE_MODELED_DATES",
        ):
            common["contextual_applicability"] = "FAIL"

        if domain == "beijing_housing":

            structural = self.graph_node(
                result, "structural_evidence"
            )

            structural_status = structural.get(
                "status", "UNKNOWN"
            )

            if structural_status not in (
                "PASS", "FAIL", "UNKNOWN"
            ):
                structural_status = "UNKNOWN"

            routes["structural"] = self.route(
                structural_status,
                provenance=structural.get("metadata", {}),
                assessment_scope="Local structural binding",
            )

            routes["semantic"] = (
                SemanticCatalogue().evaluate(result)
            )

        elif domain == "python_asyncio":

            routes["semantic"] = self.route(
                "UNKNOWN",
                reason="Documentary interpretation remains unreviewed",
            )

            runtime = result.get("runtime_evidence", {})

            observations = runtime.get("observations", [])

            unique_contexts = set()
            duplicates = False

            for observation in observations:

                context = observation.get("context", {})

                key = (
                    context.get("platform"),
                    context.get("event_loop"),
                )

                if key in unique_contexts:
                    duplicates = True

                unique_contexts.add(key)

            contradiction = (
                runtime.get("disagreements", 0) > 0
                or result.get("status") == "EVIDENCE_CONFLICT"
            )

            executable_status = "UNKNOWN"

            if contradiction:

                executable_status = "FAIL"

            elif (
                not duplicates
                and runtime.get("coverage") == 1.0
                and observations
                and all(
                    item.get("status") == "PASS"
                    for item in observations
                )
            ):

                executable_status = "PASS"

            routes["executable"] = self.route(
                executable_status,
                contradiction=contradiction,
                coverage=runtime.get("coverage", 0.0),
                duplicate_observations=duplicates,
                observations=observations,
                assessment_scope="Recorded local runtime behavior",
            )

        report = self.router.evaluate(common, routes)

        report["domain"] = domain

        report["candidate"] = candidate

        report["independent_review"] = "PENDING"

        report["assessment_origin"] = (
            "BACKEND_EVIDENCE_ASSESSMENTS"
        )

        report["acceptance_authorized"] = False

        return report
