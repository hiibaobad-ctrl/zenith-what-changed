import unittest
from itertools import product

from atgr.context_engine import ContextDecisionEngine
from atgr.multi_domain_service import MultiDomainService


class TestAdvancedReasoning(unittest.TestCase):

    def test_xor_zero_information_gain(self):

        rows = [
            {
                "a": a,
                "b": b,
                "outcome": "YES" if a != b else "NO",
            }
            for a, b in product([0, 1], repeat=2)
        ]

        engine = ContextDecisionEngine(
            {"a": [0, 1], "b": [0, 1]},
            {"v1": rows},
        )

        result = engine.analyze("v1", {})

        self.assertEqual(result["status"], "ASK")

        self.assertEqual(
            result["refinement"]["selection_method"],
            "ATTRIBUTE_INTERACTION_FALLBACK",
        )

    def test_xor_resolves_after_questions(self):

        rows = [
            {
                "a": a,
                "b": b,
                "outcome": "YES" if a != b else "NO",
            }
            for a, b in product([0, 1], repeat=2)
        ]

        engine = ContextDecisionEngine(
            {"a": [0, 1], "b": [0, 1]},
            {"v1": rows},
        )

        self.assertEqual(
            engine.analyze("v1", {"a": 0})["status"],
            "ASK",
        )

        self.assertEqual(
            engine.analyze(
                "v1", {"a": 0, "b": 1}
            )["candidate"],
            "YES",
        )

    def test_constrained_universe(self):

        engine = ContextDecisionEngine(
            {"a": [0, 1], "b": [0, 1]},
            {
                "v1": [
                    {"a": 0, "b": 0, "outcome": "YES"},
                    {"a": 1, "b": 1, "outcome": "NO"},
                ]
            },
            admissible=[
                {"a": 0, "b": 0},
                {"a": 1, "b": 1},
            ],
        )

        self.assertEqual(
            engine.analyze(
                "v1", {"a": 0, "b": 1}
            )["status"],
            "OUTSIDE_MODELED_CONTEXT",
        )


class TestMultiDomainService(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.service = MultiDomainService()

    def test_two_domains(self):

        self.assertEqual(
            len(self.service.health()["supported_domains"]),
            2,
        )

    def test_software_comparison(self):

        result = self.service.compare({
            "domain": "python_asyncio",
            "claim_id": "ASYNCIO_SUBPROCESS_SUPPORT",
            "before_version": "3.7",
            "after_version": "3.11",
            "facts": {
                "platform": "windows",
                "event_loop": "default",
            },
        })

        self.assertEqual(
            result["before"]["candidate"],
            "UNSUPPORTED",
        )

        self.assertEqual(
            result["after"]["candidate"],
            "SUPPORTED",
        )

    def test_cross_platform_runtime_coverage(self):

        result = self.service.analyze({
            "domain": "python_asyncio",
            "claim_id": "ASYNCIO_SUBPROCESS_SUPPORT",
            "version": "3.11",
            "facts": {
                "event_loop": "default",
            },
        })

        self.assertEqual(
            result["runtime_evidence"]["coverage"],
            1.0,
        )

        self.assertFalse(
            result["verification_gate"]["all_checks_passed"]
        )

    def test_runtime_disagreement_blocks_candidate(self):

        from copy import deepcopy
        from atgr.software_reasoner import SoftwareReasoner

        engine = SoftwareReasoner()

        engine.runtime = deepcopy(engine.runtime)

        for probe in engine.runtime["results"]:

            if probe["event_loop"] == "default":

                probe["outcome"] = "UNSUPPORTED"

        result = engine.analyze(
            "3.11",
            {
                "platform": "windows",
                "event_loop": "default",
            },
        )

        self.assertEqual(
            result["status"],
            "INTEGRITY_FAILURE",
        )

        self.assertIsNone(result["candidate"])


if __name__ == "__main__":
    unittest.main()
