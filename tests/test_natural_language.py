import unittest

from atgr.natural_language_service import NaturalLanguageService


class TestNaturalLanguage(unittest.TestCase):

    def setUp(self):
        self.service = NaturalLanguageService()

    def ingest(self, text):
        return self.service.ingest({"text": text})

    def test_english_extraction(self):

        result = self.ingest(
            "Does asyncio subprocess work on Windows "
            "with the default event loop in Python 3.11?"
        )

        self.assertEqual(
            result["request"]["facts"],
            {
                "platform": "windows",
                "event_loop": "default",
            },
        )

        self.assertEqual(
            result["request"]["version"], "3.11"
        )

    def test_chinese_extraction(self):

        result = self.ingest(
            "Python 3.11 默认事件循环支持 asyncio 异步子进程吗？"
        )

        self.assertEqual(
            result["request"]["facts"]["event_loop"],
            "default",
        )

    def test_negated_fact_withheld(self):

        result = self.ingest(
            "I do not use the default event loop. "
            "Does asyncio subprocess work?"
        )

        self.assertNotIn(
            "event_loop", result["request"]["facts"]
        )

        self.assertEqual(
            result["withheld_facts"]["event_loop"],
            "default",
        )

    def test_multiple_platforms(self):

        result = self.ingest(
            "Does asyncio subprocess work on Windows and Linux?"
        )

        self.assertIn("platform", result["ambiguities"])

        self.assertNotIn(
            "platform", result["request"]["facts"]
        )

    def test_multiple_versions(self):

        result = self.ingest(
            "Does asyncio subprocess work in Python 3.7 and 3.11?"
        )

        self.assertIn("version", result["ambiguities"])
        self.assertIsNone(result["request"]["version"])

    def test_patch_version_withheld(self):

        result = self.ingest(
            "Does asyncio subprocess work in Python 3.11.9?"
        )

        self.assertIsNone(result["request"]["version"])

        self.assertEqual(
            result["withheld_facts"]["version"], "3.11.9"
        )

    def test_claim_mismatch(self):

        result = self.ingest(
            "How does asyncio subprocess termination work?"
        )

        self.assertEqual(
            result["status"],
            "CLAIM_CONFIRMATION_REQUIRED",
        )

        self.assertIsNone(result["request"])

    def test_unrelated_claim(self):

        result = self.ingest(
            "How can I learn mathematics?"
        )

        self.assertEqual(
            result["status"], "UNSUPPORTED_CLAIM"
        )

    def test_housing_no_invented_context(self):

        result = self.ingest(
            "北京公积金贷款政策在2023-11-01是否发生变化？"
        )

        self.assertEqual(
            result["request"]["facts"],
            {"application_date": "2023-11-01"},
        )

    def test_no_automatic_execution(self):

        result = self.ingest(
            "Does asyncio subprocess work on Windows?"
        )

        self.assertFalse(result["automatic_execution"])

        self.assertTrue(result["requires_confirmation"])

    def test_empty_text(self):

        with self.assertRaises(ValueError):
            self.ingest("")

    def test_invalid_type(self):

        with self.assertRaises(ValueError):
            self.ingest(123)

    def test_oversized_input(self):

        with self.assertRaises(ValueError):
            self.ingest("a" * 12001)

    def test_trace_offsets(self):

        result = self.ingest(
            "Does asyncio subprocess work on Windows in Python 3.11?"
        )

        text = result["normalized_text"]

        for item in result["extraction_trace"]:

            self.assertEqual(
                text[item["start"]:item["end"]],
                item["matched_text"],
            )


if __name__ == "__main__":
    unittest.main()
