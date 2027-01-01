import re
import unicodedata


def inspect_text(text):

    if not isinstance(text, str):

        return {
            "valid": False,
            "reason": "INVALID_TYPE",
        }

    text = unicodedata.normalize(
        "NFC", text
    ).strip()

    if not text:

        return {
            "valid": False,
            "reason": "EMPTY_TEXT",
        }

    length = len(text)

    question_marks = text.count("?")

    replacement_chars = text.count("\ufffd")

    question_density = (
        question_marks / length
    )

    longest_question_run = max(
        (
            len(match)
            for match in re.findall(r"\?+", text)
        ),
        default=0,
    )

    content_chars = sum(
        unicodedata.category(char).startswith(
            ("L", "N")
        )
        for char in text
    )

    issues = []

    if replacement_chars:

        issues.append(
            "UNICODE_REPLACEMENT_CHARACTER"
        )

    if (
        longest_question_run >= 4
        and question_density >= 0.20
    ):

        issues.append(
            "SUSPECTED_ENCODING_CORRUPTION"
        )

    if not content_chars:

        issues.append(
            "NO_SEMANTIC_CONTENT"
        )

    return {
        "valid": not issues,
        "status": (
            "PASS" if not issues else "FAIL"
        ),
        "issues": issues,
        "length": length,
        "question_mark_count": question_marks,
        "question_mark_density": question_density,
        "longest_question_run": longest_question_run,
        "replacement_characters": replacement_chars,
        "content_characters": content_chars,
    }


def require_valid_text(text, field="text"):

    result = inspect_text(text)

    if not result["valid"]:

        raise ValueError(
            f"Input integrity failure in {field}: "
            f"{result}"
        )

    return result
