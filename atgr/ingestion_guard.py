import re
from copy import deepcopy


class IngestionGuard:

    NEGATION_PATTERNS = (
        r"\bnot\b",
        r"\bnever\b",
        r"\bwithout\b",
        r"\bdon['’]t\b",
        r"\bdoesn['’]t\b",
        r"\bisn['’]t\b",
        r"\bcan['’]t\b",
        r"不是",
        r"没有",
        r"并非",
        r"不使用",
        r"未使用",
    )

    def evaluate(self, result):

        result = deepcopy(result)

        if result.get("request") is None:
            return result

        text = result.get("normalized_text", "")
        request = result["request"]

        warnings = []
        withheld = {}
        negations = []

        for pattern in self.NEGATION_PATTERNS:

            for match in re.finditer(pattern, text):

                negations.append({
                    "text": match.group(),
                    "start": match.start(),
                    "end": match.end(),
                })

        if negations:

            warnings.append({
                "code": "POSSIBLE_NEGATION",
                "matches": negations,
            })

            withheld.update(request["facts"])
            request["facts"] = {}

        if result.get("ambiguities"):

            warnings.append({
                "code": "AMBIGUOUS_CONTEXT",
                "fields": result["ambiguities"],
            })

        if request["domain"] == "python_asyncio":

            unsupported_platforms = list(re.finditer(
                r"(?<![a-z])(?:macos|mac\s+os(?:\s+x)?|"
                r"os\s+x|darwin|freebsd|openbsd|netbsd|"
                r"android|ios)(?![a-z])|????",
                text,
            ))

            if unsupported_platforms:

                mentions = [
                    {
                        "text": match.group(),
                        "start": match.start(),
                        "end": match.end(),
                    }
                    for match in unsupported_platforms
                ]

                warnings.append({
                    "code": "PLATFORM_NOT_MODELED",
                    "mentions": mentions,
                    "supported_platforms": [
                        "windows", "linux"
                    ],
                })

                withheld.update(request.get("facts", {}))

                withheld["platform_mentions"] = [
                    match.group()
                    for match in unsupported_platforms
                ]

                result.update({
                    "status": "OUT_OF_SCOPE_CONTEXT",
                    "request": None,
                    "warnings": warnings,
                    "withheld_facts": withheld,
                    "requires_confirmation": True,
                    "automatic_execution": False,
                    "extraction_reliability":
                        "REVIEW_REQUIRED",
                })

                return result

            version = request.get("version")

            if version and version not in ("3.7", "3.11"):

                warnings.append({
                    "code": "VERSION_NOT_EXACTLY_MODELED",
                    "observed_version": version,
                    "supported_versions": ["3.7", "3.11"],
                })

                withheld["version"] = version
                request["version"] = None

            if negations and request.get("version"):

                withheld["version"] = request["version"]
                request["version"] = None

            if re.search(
                r"terminate|termination|kill|signal|"
                r"终止|结束进程|信号",
                text,
            ):

                warnings.append({
                    "code": "POSSIBLE_CLAIM_MISMATCH",
                })

                result["proposed_request"] = request
                result["request"] = None

                result["status"] = (
                    "CLAIM_CONFIRMATION_REQUIRED"
                )

        result["warnings"] = warnings
        result["withheld_facts"] = withheld
        result["requires_confirmation"] = True
        result["automatic_execution"] = False

        result["extraction_reliability"] = (
            "REVIEW_REQUIRED"
            if warnings
            else "UNCONFIRMED_EXTRACTION"
        )

        return result
