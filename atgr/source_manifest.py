import json
import hmac

from bs4 import BeautifulSoup

from atgr.structured_evidence import (
    extract_table,
    sha256,
)

from pathlib import Path

from atgr.verification import (
    SourceVerifier,
    fingerprint,
)


class SourceManifestError(ValueError):
    pass


class SourceManifestVerifier:

    def __init__(
        self,
        manifest_path="knowledge/source_manifest.json",
    ):

        self.manifest = json.loads(
            Path(manifest_path).read_text(
                encoding="utf-8-sig"
            )
        )

        self.source = SourceVerifier(
            "beijing_evidence.json"
        )

    def validate_documents(self):

        reports = []

        for source_id, expected in (
            self.manifest["documents"].items()
        ):

            document = self.source.load(
                source_id
            )

            observed = fingerprint(
                document["text"]
            )

            expected_hash = expected[
                "text_sha256"
            ]

            if not hmac.compare_digest(
                observed,
                expected_hash,
            ):

                raise SourceManifestError(
                    f"Source snapshot changed: {source_id}"
                )

            reports.append({
                "source_id": source_id,
                "status": "SNAPSHOT_MATCHED",
                "sha256": observed,
            })

        return reports

    def validate_table(self, report):

        expected = self.manifest[
            "classification_table"
        ]

        candidates = [
            table
            for table in report["tables"]
            if table["table_index"]
            == expected["table_index"]
        ]

        if len(candidates) != 1:

            raise SourceManifestError(
                "Reference table unavailable"
            )

        table = candidates[0]

        if not hmac.compare_digest(
            table["table_sha256"],
            expected["table_sha256"],
        ):

            raise SourceManifestError(
                "Reference table fingerprint changed"
            )

        markup = table.get("table_markup")

        if not isinstance(markup, str) or not markup:
            raise SourceManifestError(
                "Original table markup unavailable"
            )

        observed_hash = sha256(
            markup.encode("utf-8")
        )

        if not hmac.compare_digest(
            observed_hash,
            expected["table_sha256"],
        ):
            raise SourceManifestError(
                "Actual table markup fingerprint mismatch"
            )

        soup = BeautifulSoup(markup, "html.parser")
        parsed = soup.find_all("table")

        if len(parsed) != 1:
            raise SourceManifestError(
                "Ambiguous table markup"
            )

        reconstructed = extract_table(parsed[0])

        def canonical(value):
            return json.dumps(
                value,
                ensure_ascii=False,
                sort_keys=True,
                separators=(",", ":"),
            )

        if canonical(reconstructed) != canonical(
            table["rows"]
        ):
            raise SourceManifestError(
                "Extracted rows differ from validated markup"
            )

        return {
            "status": "TABLE_FINGERPRINT_MATCHED",
            "row_binding_verified": True,
            "table_index": table["table_index"],
            "sha256": table["table_sha256"],
        }

    def validate(self):

        documents = self.validate_documents()

        report = json.loads(
            Path(
                "experiments/e008_structured_evidence.json"
            ).read_text(encoding="utf-8-sig")
        )

        table = self.validate_table(report)

        return {
            "status": "REFERENCE_FINGERPRINTS_MATCHED",
            "documents": documents,
            "table": table,
            "independent_review": "PENDING",
        }


if __name__ == "__main__":

    print(json.dumps(
        SourceManifestVerifier().validate(),
        indent=2,
    ))
