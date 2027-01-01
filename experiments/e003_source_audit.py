import json
from pathlib import Path

from atgr.verification import SourceVerifier

verifier = SourceVerifier(
    "beijing_evidence.json"
)

source_ids = [
    "official_2018_policy",
    "official_2023_policy",
    "official_2018_gazette",
]

results = []

for source_id in source_ids:

    print("\n" + "=" * 70)
    print("SOURCE:", source_id)

    try:

        doc = verifier.load(source_id)

        print("SHA256:", doc["sha256"])
        print("CHARACTERS:", len(doc["text"]))
        print("URL:", doc["final_url"])

        path = Path(
            f"experiments/{source_id}_inspection.txt"
        )

        numbered = "\n".join(
            f"{i:04d}: {line}"
            for i, line in enumerate(
                doc["text"].splitlines()
            )
        )

        path.write_text(
            numbered,
            encoding="utf-8",
        )

        print(numbered)

        results.append({
            "source_id": source_id,
            "status": "RETRIEVED",
            "sha256": doc["sha256"],
            "characters": len(doc["text"]),
        })

    except Exception as exc:

        print("ERROR:", str(exc))

        results.append({
            "source_id": source_id,
            "status": "UNAVAILABLE",
            "error": str(exc),
        })

Path(
    "experiments/e003_source_audit.json"
).write_text(
    json.dumps(
        results,
        ensure_ascii=False,
        indent=2,
    ),
    encoding="utf-8",
)
