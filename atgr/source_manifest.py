import json
import hmac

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

        return {
            "status": "TABLE_FINGERPRINT_MATCHED",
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
