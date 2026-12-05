import unittest

from atgr.integrity import (
    inspect_text,
    require_valid_text,
)


class TestInputIntegrity(unittest.TestCase):

    def test_valid_chinese(self):

        self.assertTrue(
            inspect_text(
                "北京市住房公积金贷款政策"
            )["valid"]
        )

    def test_valid_english(self):

        self.assertTrue(
            inspect_text(
                "The policy changed in November."
            )["valid"]
        )

    def test_valid_question(self):

        self.assertTrue(
            inspect_text(
                "Is this policy still applicable?"
            )["valid"]
        )

    def test_chinese_question(self):

        self.assertTrue(
            inspect_text(
                "这条回答还适用吗？"
            )["valid"]
        )

    def test_corrupted_hypothesis(self):

        self.assertFalse(
            inspect_text(
                "????????????????????????"
            )["valid"]
        )

    def test_partial_corruption(self):

        self.assertFalse(
            inspect_text(
                "2023?11?1????????????????????"
            )["valid"]
        )

    def test_replacement_character(self):

        self.assertFalse(
            inspect_text(
                "Policy\ufffdchanged"
            )["valid"]
        )

    def test_empty_input(self):

        self.assertFalse(
            inspect_text("  ")["valid"]
        )

    def test_invalid_type(self):

        self.assertFalse(
            inspect_text(None)["valid"]
        )

    def test_punctuation_only(self):

        self.assertFalse(
            inspect_text("!!!")["valid"]
        )

    def test_rejection(self):

        with self.assertRaises(ValueError):

            require_valid_text(
                "2023????????????????",
                "hypothesis",
            )

    def test_unicode_normalization(self):

        self.assertTrue(
            inspect_text("Cafe\u0301")["valid"]
        )


if __name__ == "__main__":
    unittest.main()
