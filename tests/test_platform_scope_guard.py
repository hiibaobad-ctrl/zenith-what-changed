import unittest

from atgr.natural_language_service import NaturalLanguageService


class TestPlatformScopeGuard(unittest.TestCase):

    def setUp(self):

        self.service = NaturalLanguageService()

    def ingest(self, text):

        return self.service.ingest({"text": text})

    def assert_outside_scope(self, text):

        result = self.ingest(text)

        self.assertEqual(
            result["status"],
            "OUT_OF_SCOPE_CONTEXT",
        )

        self.assertIsNone(result["request"])

        self.assertFalse(result["automatic_execution"])

        self.assertIn(
            "PLATFORM_NOT_MODELED",
            [
                item["code"]
                for item in result["warnings"]
            ],
        )

    def test_macos(self):

        self.assert_outside_scope(
            "Can Python 3.11 asyncio run subprocesses "
            "on macOS with the default event loop?"
        )

    def test_macos_aliases(self):

        for platform in ("Mac OS X", "OS X", "Darwin"):

            with self.subTest(platform=platform):

                self.assert_outside_scope(
                    f"Python 3.11 asyncio subprocess "
                    f"support on {platform}"
                )

    def test_chinese_question(self):

        self.assert_outside_scope(
            "Python 3.11 在 macOS 上使用默认事件循环时，"
            "asyncio 是否支持子进程？"
        )

    def test_other_unsupported_platforms(self):

        for platform in (
            "FreeBSD", "OpenBSD", "NetBSD",
            "Android", "iOS",
        ):

            with self.subTest(platform=platform):

                self.assert_outside_scope(
                    f"Python 3.11 asyncio subprocess "
                    f"support on {platform}"
                )

    def test_mixed_supported_and_unsupported(self):

        self.assert_outside_scope(
            "Python 3.11 asyncio subprocess support "
            "on Windows or macOS?"
        )

    def test_missing_platform_remains_unspecified(self):

        result = self.ingest(
            "Python 3.11 asyncio subprocess support "
            "using the default event loop?"
        )

        self.assertEqual(
            result["status"],
            "CONTEXT_CONFIRMATION_REQUIRED",
        )

        self.assertNotIn(
            "platform",
            result["request"]["facts"],
        )

    def test_supported_platforms_preserved(self):

        for platform in ("Windows", "Linux"):

            with self.subTest(platform=platform):

                result = self.ingest(
                    f"Python 3.11 asyncio subprocess "
                    f"support on {platform} "
                    f"using the default event loop?"
                )

                self.assertEqual(
                    result["status"],
                    "CONTEXT_CONFIRMATION_REQUIRED",
                )

                self.assertEqual(
                    result["request"]["facts"]["platform"],
                    platform.lower(),
                )


if __name__ == "__main__":

    unittest.main()
