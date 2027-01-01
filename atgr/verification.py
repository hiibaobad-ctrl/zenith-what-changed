import hashlib
import json
import re
import unicodedata

from datetime import datetime, timezone
from pathlib import Path

import requests
from bs4 import BeautifulSoup


def normalize(text):
    text = unicodedata.normalize("NFKC", text)
    return re.sub(r"\s+", "", text)


def fingerprint(text):
    return hashlib.sha256(
        text.encode("utf-8")
    ).hexdigest()


class SourceVerifier:

    def __init__(
        self,
        evidence_path,
        cache_dir="data/sources",
    ):
        self.data = json.loads(
            Path(evidence_path).read_text(
                encoding="utf-8-sig"
            )
        )

        self.sources = self.data["sources"]
        self.cache = Path(cache_dir)
        self.cache.mkdir(
            parents=True,
            exist_ok=True,
        )

    def retrieve(self, source_id):
        if source_id not in self.sources:
            raise ValueError("Unknown source")

        source = self.sources[source_id]

        response = requests.get(
            source["url"],
            timeout=25,
            headers={
                "User-Agent": "WhatChangedResearch/0.1"
            },
        )

        response.raise_for_status()

        soup = BeautifulSoup(
            response.content,
            "html.parser",
        )

        for element in soup([
            "script",
            "style",
            "noscript",
        ]):
            element.decompose()

        text = soup.get_text(
            separator="\n",
            strip=True,
        )

        if len(text) < 200:
            raise ValueError(
                "Insufficient extracted source text"
            )

        metadata = {
            "source_id": source_id,
            "requested_url": source["url"],
            "final_url": response.url,
            "http_status": response.status_code,
            "retrieved_at": datetime.now(
                timezone.utc
            ).isoformat(),
            "sha256": fingerprint(text),
            "characters": len(text),
            "text": text,
        }

        path = self.cache / f"{source_id}.json"

        path.write_text(
            json.dumps(
                metadata,
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )

        return metadata

    def load(self, source_id):
        if source_id not in self.sources:
            raise ValueError("Unknown source")

        path = self.cache / f"{source_id}.json"

        if not path.exists():
            return self.retrieve(source_id)

        document = json.loads(
            path.read_text(encoding="utf-8")
        )

        if document["source_id"] != source_id:
            raise ValueError("Source identity mismatch")

        if document["requested_url"] != (
            self.sources[source_id]["url"]
        ):
            raise ValueError("Source URL mismatch")

        if fingerprint(document["text"]) != (
            document["sha256"]
        ):
            raise ValueError(
                "Source fingerprint mismatch"
            )

        return document

    def verify_quote(self, source_id, quote):
        if not normalize(quote):
            return {
                "status": "INVALID_QUOTE",
                "source_id": source_id,
            }

        try:
            document = self.load(source_id)

        except Exception as exc:
            return {
                "status": "SOURCE_UNAVAILABLE",
                "source_id": source_id,
                "error": str(exc),
            }

        matched = (
            normalize(quote)
            in normalize(document["text"])
        )

        return {
            "source_id": source_id,
            "quote": quote,
            "status": (
                "QUOTE_MATCHED"
                if matched
                else "QUOTE_NOT_FOUND"
            ),
            "source_hash": document["sha256"],
            "source_url": document["final_url"],
            "semantic_entailment": "PENDING",
            "retrieved_at": document["retrieved_at"],
        }

    def audit(self):
        results = []

        for record in self.data["results"]:
            checks = []

            for excerpt in record["evidence"]:
                checks.append(
                    self.verify_quote(
                        excerpt["source_id"],
                        excerpt["quote"],
                    )
                )

            matched = bool(checks) and all(
                item["status"] == "QUOTE_MATCHED"
                for item in checks
            )

            results.append({
                "application_date": (
                    record["application_date"]
                ),
                "loan_type": record["loan_type"],
                "classification": (
                    record["classification"]
                ),
                "quotation_fidelity": (
                    "PASS" if matched else "FAIL"
                ),
                "claim_verification": "PENDING",
                "checks": checks,
            })

        checks = [
            check
            for result in results
            for check in result["checks"]
        ]

        matches = sum(
            item["status"] == "QUOTE_MATCHED"
            for item in checks
        )

        return {
            "total_quotes": len(checks),
            "matched_quotes": matches,
            "quotation_match_rate": (
                matches / len(checks)
                if checks else 0
            ),
            "results": results,
        }


if __name__ == "__main__":
    verifier = SourceVerifier(
        "beijing_evidence.json"
    )

    report = verifier.audit()

    Path("data/verification_report.json").write_text(
        json.dumps(
            report,
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    print(json.dumps(
        report,
        ensure_ascii=False,
        indent=2,
    ))
