import json
from pathlib import Path

from atgr.structured_evidence import (
    StructuredEvidenceExtractor,
)

data = json.loads(
    Path("beijing_evidence.json").read_text(
        encoding="utf-8-sig"
    )
)

url = data["sources"][
    "official_2018_policy"
]["url"]

engine = StructuredEvidenceExtractor()

report = engine.retrieve(url)

print("HTML SHA256:", report["html_sha256"])
print("TABLES FOUND:", len(report["tables"]))

for table in report["tables"]:

    print("\nTABLE:", table["table_index"])

    for index, row in enumerate(
        table["rows"]
    ):

        values = [
            cell["text"] if cell else ""
            for cell in row
        ]

        print(index, "|", " | ".join(values))

Path(
    "experiments/e008_structured_evidence.json"
).write_text(
    json.dumps(
        report,
        ensure_ascii=False,
        indent=2,
    ),
    encoding="utf-8",
)

print("\nE008 completed.")
