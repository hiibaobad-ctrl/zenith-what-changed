import unittest

from unittest.mock import patch, Mock

import requests

from atgr.local_ai_service import LocalAIService


class TestLocalAIService(unittest.TestCase):

    def setUp(self):

        self.service = LocalAIService()

    @patch("atgr.local_ai_service.requests.get")
    def test_provider_unavailable(self, get):

        get.side_effect = requests.ConnectionError()

        result = self.service.status()

        self.assertFalse(result["available"])

        self.assertEqual(
            result["status"],
            "LOCAL_AI_UNAVAILABLE",
        )

    @patch("atgr.local_ai_service.requests.get")
    def test_model_available(self, get):

        response = Mock()

        response.json.return_value = {
            "models": [
                {"name": "qwen3:8b"}
            ]
        }

        get.return_value = response

        result = self.service.status()

        self.assertTrue(result["available"])

        self.assertEqual(
            result["status"],
            "AI_READY",
        )

    @patch("atgr.local_ai_service.requests.get")
    def test_model_missing(self, get):

        response = Mock()

        response.json.return_value = {
            "models": []
        }

        get.return_value = response

        result = self.service.status()

        self.assertEqual(
            result["status"],
            "MODEL_NOT_INSTALLED",
        )

    def test_unavailable_proposal(self):

        with patch.object(
            self.service,
            "status",
            return_value={"available": False},
        ):

            result = self.service.propose({})

        self.assertEqual(
            result["status"],
            "AI_UNAVAILABLE",
        )

        self.assertIsNone(result["model"])

    def test_provider_failure(self):

        with patch.object(
            self.service,
            "status",
            return_value={"available": True},
        ):

            with patch.object(
                self.service.service,
                "propose",
                side_effect=requests.Timeout(),
            ):

                result = self.service.propose({})

        self.assertEqual(
            result["status"],
            "AI_PROVIDER_FAILURE",
        )

    def test_invalid_proposal(self):

        with patch.object(
            self.service,
            "status",
            return_value={"available": True},
        ):

            with patch.object(
                self.service.service,
                "propose",
                side_effect=ValueError("Invalid JSON"),
            ):

                result = self.service.propose({})

        self.assertEqual(
            result["status"],
            "AI_PROPOSAL_REJECTED",
        )

        self.assertFalse(
            result["acceptance_authorized"]
        )

    def test_successful_delegation(self):

        expected = {
            "status": "AI_PROPOSAL_REVIEW_REQUIRED",
            "automatic_execution": False,
            "acceptance_authorized": False,
        }

        with patch.object(
            self.service,
            "status",
            return_value={"available": True},
        ):

            with patch.object(
                self.service.service,
                "propose",
                return_value=expected,
            ):

                result = self.service.propose({})

        self.assertEqual(result, expected)


if __name__ == "__main__":

    unittest.main()
