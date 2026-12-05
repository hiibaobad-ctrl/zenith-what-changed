import json
from dataclasses import dataclass, field


VALID_STATES = {
    "PASS",
    "FAIL",
    "UNKNOWN",
}


@dataclass
class EvidenceNode:

    node_id: str
    node_type: str
    description: str

    local_status: str = "UNKNOWN"

    dependencies: list = field(
        default_factory=list
    )

    metadata: dict = field(
        default_factory=dict
    )


class EvidenceGraph:

    def __init__(self):
        self.nodes = {}

    def add_node(self, node):

        if node.node_id in self.nodes:
            raise ValueError(
                f"Duplicate node: {node.node_id}"
            )

        if node.local_status not in VALID_STATES:
            raise ValueError(
                "Invalid local verification state"
            )

        self.nodes[node.node_id] = node

    def evaluate(self):

        cache = {}
        visiting = set()

        def visit(node_id):

            if node_id in cache:
                return cache[node_id]

            if node_id in visiting:
                raise ValueError(
                    f"Dependency cycle: {node_id}"
                )

            if node_id not in self.nodes:
                raise ValueError(
                    f"Missing dependency: {node_id}"
                )

            visiting.add(node_id)

            node = self.nodes[node_id]

            parents = {
                parent: visit(parent)["status"]
                for parent in node.dependencies
            }

            failed = [
                parent
                for parent, status in parents.items()
                if status in ("FAIL", "BLOCKED")
            ]

            unknown = [
                parent
                for parent, status in parents.items()
                if status == "UNKNOWN"
            ]

            if node.local_status == "FAIL":
                status = "FAIL"

            elif failed:
                status = "BLOCKED"

            elif (
                node.local_status == "UNKNOWN"
                or unknown
            ):
                status = "UNKNOWN"

            else:
                status = "PASS"

            result = {
                "node_id": node.node_id,
                "node_type": node.node_type,
                "description": node.description,
                "local_status": node.local_status,
                "status": status,
                "dependencies": node.dependencies,
                "dependency_statuses": parents,
                "failed_dependencies": failed,
                "unknown_dependencies": unknown,
                "metadata": node.metadata,
            }

            visiting.remove(node_id)

            cache[node_id] = result

            return result

        for node_id in self.nodes:
            visit(node_id)

        return cache

    def ancestors(self, node_id):

        if node_id not in self.nodes:
            raise ValueError("Unknown node")

        self.evaluate()

        found = set()
        pending = list(
            self.nodes[node_id].dependencies
        )

        while pending:

            current = pending.pop()

            if current in found:
                continue

            found.add(current)

            pending.extend(
                self.nodes[current].dependencies
            )

        return sorted(found)

    def report(self, conclusion_id):

        results = self.evaluate()

        if conclusion_id not in results:
            raise ValueError("Unknown conclusion")

        relevant = set(
            self.ancestors(conclusion_id)
        )

        relevant.add(conclusion_id)

        nodes = [
            result
            for node_id, result in results.items()
            if node_id in relevant
        ]

        counts = {
            status: sum(
                n["status"] == status
                for n in nodes
            )
            for status in (
                "PASS",
                "FAIL",
                "UNKNOWN",
                "BLOCKED",
            )
        }

        return {
            "conclusion": results[conclusion_id],
            "node_count": len(nodes),
            "status_counts": counts,
            "blocking_nodes": [
                n["node_id"]
                for n in nodes
                if n["status"] in (
                    "FAIL", "UNKNOWN"
                )
            ],
            "nodes": nodes,
            "edges": [
                {
                    "from": parent,
                    "to": node["node_id"],
                }
                for node in nodes
                for parent in node["dependencies"]
            ],
        }
