import unittest

from atgr.evidence_graph import (
    EvidenceGraph,
    EvidenceNode,
)


class TestEvidenceGraph(unittest.TestCase):

    def make_graph(self, status):

        graph = EvidenceGraph()

        graph.add_node(
            EvidenceNode(
                "evidence",
                "source",
                "Evidence check",
                status,
            )
        )

        graph.add_node(
            EvidenceNode(
                "claim",
                "semantic",
                "Semantic claim",
                "PASS",
                ["evidence"],
            )
        )

        graph.add_node(
            EvidenceNode(
                "conclusion",
                "conclusion",
                "Final conclusion",
                "PASS",
                ["claim"],
            )
        )

        return graph

    def test_all_dependencies_pass(self):

        graph = self.make_graph("PASS")

        self.assertEqual(
            graph.report("conclusion")
            ["conclusion"]["status"],
            "PASS",
        )

    def test_failed_evidence_propagates(self):

        graph = self.make_graph("FAIL")

        results = graph.evaluate()

        self.assertEqual(
            results["claim"]["status"],
            "BLOCKED",
        )

        self.assertEqual(
            results["conclusion"]["status"],
            "BLOCKED",
        )

    def test_unknown_evidence_propagates(self):

        graph = self.make_graph("UNKNOWN")

        self.assertEqual(
            graph.evaluate()
            ["conclusion"]["status"],
            "UNKNOWN",
        )

    def test_missing_dependency(self):

        graph = EvidenceGraph()

        graph.add_node(
            EvidenceNode(
                "conclusion",
                "conclusion",
                "Missing dependency",
                "PASS",
                ["nonexistent"],
            )
        )

        with self.assertRaises(ValueError):
            graph.evaluate()

    def test_cycle_detection(self):

        graph = EvidenceGraph()

        graph.add_node(
            EvidenceNode(
                "a", "claim", "A",
                "PASS", ["b"],
            )
        )

        graph.add_node(
            EvidenceNode(
                "b", "claim", "B",
                "PASS", ["a"],
            )
        )

        with self.assertRaises(ValueError):
            graph.evaluate()

    def test_duplicate_node(self):

        graph = self.make_graph("PASS")

        with self.assertRaises(ValueError):

            graph.add_node(
                EvidenceNode(
                    "claim",
                    "semantic",
                    "Duplicate",
                    "PASS",
                )
            )

    def test_traceable_ancestors(self):

        graph = self.make_graph("PASS")

        self.assertEqual(
            graph.ancestors("conclusion"),
            ["claim", "evidence"],
        )

    def test_report_edges(self):

        graph = self.make_graph("PASS")

        report = graph.report("conclusion")

        self.assertEqual(
            len(report["edges"]), 2
        )

    def test_irrelevant_node_exclusion(self):

        graph = self.make_graph("PASS")

        graph.add_node(
            EvidenceNode(
                "unrelated",
                "claim",
                "Unrelated failed claim",
                "FAIL",
            )
        )

        report = graph.report("conclusion")

        self.assertEqual(
            report["node_count"], 3
        )

        self.assertEqual(
            report["conclusion"]["status"],
            "PASS",
        )

    def test_local_contradiction(self):

        graph = self.make_graph("PASS")

        graph.nodes["claim"].local_status = "FAIL"

        results = graph.evaluate()

        self.assertEqual(
            results["claim"]["status"], "FAIL"
        )

        self.assertEqual(
            results["conclusion"]["status"],
            "BLOCKED",
        )


if __name__ == "__main__":
    unittest.main()
