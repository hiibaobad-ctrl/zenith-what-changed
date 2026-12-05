import json
import subprocess
import sys

from pathlib import Path

from atgr.source_manifest import (
    SourceManifestVerifier,
)

from atgr.structural_binding import (
    StructuralPolicyBinder,
)

from atgr.historical_reasoner import (
    HistoricalReasoner,
)


def bootstrap():

    print("[1/4] Checking primary-source snapshots")

    verifier = SourceManifestVerifier()

    for result in verifier.validate_documents():

        print(
            result["source_id"],
            result["status"],
        )

    print("[2/4] Checking structured evidence")

    table_path = Path(
        "experiments/e008_structured_evidence.json"
    )

    regenerate = not table_path.exists()

    if not regenerate:

        cached = json.loads(
            table_path.read_text(
                encoding="utf-8-sig"
            )
        )

        regenerate = any(
            "table_markup" not in table
            for table in cached["tables"]
        )

    if regenerate:

        subprocess.run(
            [
                sys.executable,
                "-m",
                "experiments.e008_structured_evidence",
            ],
            check=True,
        )

    result = verifier.validate()

    print(result["status"])

    print("[3/4] Reconstructing evidence bindings")

    bindings = StructuralPolicyBinder().build()

    print(bindings["status"])

    print("[4/4] Checking reasoning initialization")

    engine = HistoricalReasoner(bindings)

    result = engine.analyze({
        **engine.REQUIRED_SCOPE,
        "application_date": "2023-10-31",
        "commercial_record_count": 1,
    })

    if result.get("candidate") != "SECOND_HOME":

        raise RuntimeError(
            "Reasoning initialization failed"
        )

    print(json.dumps({
        "status": "BOOTSTRAP_SUCCESS",
        "candidate": result["candidate"],
        "verification":
            result["verification_gate"]["status"],
        "review": result["review_status"],
    }, indent=2))


if __name__ == "__main__":
    bootstrap()
