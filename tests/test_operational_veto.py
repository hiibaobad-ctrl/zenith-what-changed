import unittest

from copy import deepcopy
from unittest.mock import patch

from atgr.multi_domain_service import MultiDomainService


class TestOperationalVeto(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.service = MultiDomainService()

    def software_request(self):

        return {
            "domain": "python_asyncio",
            "claim_id": "ASYNCIO_SUBPROCESS_SUPPORT",
            "version": "3.11",
            "facts": {
                "platform": "windows",
                "event_loop": "default",
            },
        }

    def housing_request(self):

        return {
            "domain": "beijing_housing",
            "loan_type": "provident_fund",
            "facts": {
                **self.service.engine.REQUIRED_SCOPE,
                "application_date": "2023-10-31",
                "commercial_record_count": 1,
            },
        }

    def contradictory_assessment(self):

        adapter = self.service.evidence_adapter
        original = adapter.evaluate

        def evaluate(domain, result):

            report = original(domain, result)

            if result.get("candidate") is None:
                return report

            routes = deepcopy(report["routes"])

            routes["semantic"] = {
                "applicable": True,
                "status": "FAIL",
                "contradiction": True,
                "origin": "CONTROLLED_TEST_INJECTION",
            }

            blocked = adapter.router.evaluate(
                report["common_checks"],
                routes,
            )

            return {
                **report,
                **blocked,
            }

        return patch.object(
            adapter,
            "evaluate",
            side_effect=evaluate,
        )

    def test_normal_candidate_preserved(self):

        result = self.service.analyze(
            self.software_request()
        )

        self.assertEqual(
            result["candidate"],
            "SUPPORTED",
        )

        self.assertEqual(
            result["multi_route_verification"]["status"],
            "INCOMPLETE",
        )

    def test_software_candidate_withheld(self):

        with self.contradictory_assessment():

            result = self.service.analyze(
                self.software_request()
            )

        self.assertEqual(
            result["status"],
            "VERIFICATION_BLOCKED",
        )

        self.assertIsNone(result["candidate"])

        self.assertEqual(
            result["model_candidate"],
            "SUPPORTED",
        )

        self.assertFalse(
            result["multi_route_verification"]
            ["acceptance_authorized"]
        )

    def test_housing_candidate_withheld(self):

        with self.contradictory_assessment():

            result = self.service.analyze(
                self.housing_request()
            )

        self.assertIsNone(result["candidate"])

        self.assertEqual(
            result["model_candidate"],
            "SECOND_HOME",
        )

    def test_software_comparison_blocked(self):

        request = self.software_request()

        request["before_version"] = "3.7"
        request["after_version"] = "3.11"

        with self.contradictory_assessment():

            result = self.service.compare(request)

        self.assertEqual(
            result["status"],
            "COMPARISON_BLOCKED",
        )

        self.assertIsNone(result["outcome_changed"])

        self.assertEqual(
            result["model_removed_questions"],
            [],
        )

    def test_housing_comparison_blocked(self):

        with self.contradictory_assessment():

            result = self.service.compare(
                self.housing_request()
            )

        self.assertEqual(
            result["status"],
            "COMPARISON_BLOCKED",
        )

        self.assertIsNone(result["outcome_changed"])

        self.assertFalse(
            result["operational_question_elimination"]
        )


if __name__ == "__main__":
    unittest.main()
