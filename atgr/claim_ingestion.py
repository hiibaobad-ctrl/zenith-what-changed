import re
import unicodedata

from atgr.integrity import require_valid_text


class ClaimIngestor:

    def ingest(self, text):

        require_valid_text(text)

        if len(text) > 12000:
            raise ValueError("Input exceeds length limit")

        normalized = unicodedata.normalize(
            "NFKC", text
        ).lower()

        software = (
            "asyncio" in normalized
            and (
                "subprocess" in normalized
                or "子进程" in normalized
            )
        )

        housing = (
            ("北京" in normalized or "beijing" in normalized)
            and (
                "公积金" in normalized
                or "provident fund" in normalized
            )
        )

        if software and housing:

            return {
                "status": "AMBIGUOUS_DOMAIN",
                "request": None,
            }

        if software:
            return self.software(normalized)

        if housing:
            return self.housing(normalized)

        return {
            "status": "UNSUPPORTED_CLAIM",
            "request": None,
        }

    def extract(self, text, field, patterns):

        matches = []

        for value, pattern in patterns.items():

            for match in re.finditer(pattern, text):

                matches.append({
                    "field": field,
                    "value": value,
                    "matched_text": match.group(),
                    "start": match.start(),
                    "end": match.end(),
                })

        values = sorted(set(
            item["value"] for item in matches
        ))

        return {
            "value": values[0] if len(values) == 1 else None,
            "ambiguous": len(values) > 1,
            "matches": matches,
        }

    def software(self, text):

        facts = {}
        ambiguities = []
        trace = []

        definitions = {
            "platform": {
                "windows": r"(?<![a-z])windows(?![a-z])",
                "linux": r"(?<![a-z])linux(?![a-z])",
            },
            "event_loop": {
                "default": r"\bdefault\b|默认",
                "proactor": r"proactor",
                "selector": r"selector",
            },
        }

        for field, patterns in definitions.items():

            result = self.extract(text, field, patterns)

            trace.extend(result["matches"])

            if result["ambiguous"]:
                ambiguities.append(field)

            elif result["value"] is not None:
                facts[field] = result["value"]

        versions = []

        for match in re.finditer(
            r"(?<![\d.])3\.\d+(?:\.\d+)?(?![\d.])",
            text,
        ):

            value = match.group()

            versions.append(value)

            trace.append({
                "field": "version",
                "value": value,
                "matched_text": value,
                "start": match.start(),
                "end": match.end(),
            })

        versions = sorted(set(versions))

        if len(versions) > 1:
            ambiguities.append("version")

        version = (
            versions[0]
            if len(versions) == 1
            else None
        )

        return {
            "status": "CONTEXT_CONFIRMATION_REQUIRED",
            "extraction_method": "Bilingual lexical rules",
            "normalized_text": text,
            "ambiguities": ambiguities,
            "extraction_trace": trace,
            "request": {
                "domain": "python_asyncio",
                "claim_id": "ASYNCIO_SUBPROCESS_SUPPORT",
                "version": version,
                "facts": facts,
            },
            "automatic_execution": False,
        }

    def housing(self, text):

        dates = sorted(set(
            re.findall(
                r"(?<!\d)\d{4}-\d{2}-\d{2}(?!\d)",
                text,
            )
        ))

        facts = {}

        if len(dates) == 1:
            facts["application_date"] = dates[0]

        return {
            "status": "CONTEXT_CONFIRMATION_REQUIRED",
            "extraction_method": "Bilingual lexical rules",
            "normalized_text": text,
            "ambiguities": (
                ["application_date"]
                if len(dates) > 1
                else []
            ),
            "request": {
                "domain": "beijing_housing",
                "loan_type": "provident_fund",
                "facts": facts,
            },
            "automatic_execution": False,
        }
