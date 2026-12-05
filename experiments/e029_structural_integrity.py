import json

from copy import deepcopy
from pathlib import Path

from atgr.source_manifest import (
    SourceManifestVerifier,
    SourceManifestError,
)


verifier = SourceManifestVerifier()

original = json.loads(
    Path(
        "experiments/e008_structured_evidence.json"
    ).read_text(encoding="utf-8-sig")
)

expected = verifier.manifest[
    "classification_table"
]

index = expected["table_index"]


def target(report):
    return next(
        table
        for table in report["tables"]
        if table["table_index"] == index
    )


def must_reject(name, report):

    try:
        verifier.validate_table(report)

    except SourceManifestError as exc:
        print("PASS:", name, "-", str(exc))
        return

    raise AssertionError(
        "Modified evidence accepted: " + name
    )


baseline = verifier.validate_table(original)

assert baseline["row_binding_verified"] is True

print("PASS: Original structural evidence")


modified = deepcopy(original)

target(modified)["rows"][2][2]["text"] = (
    "MODIFIED CLASSIFICATION"
)

must_reject(
    "Modified policy decision",
    modified,
)


modified = deepcopy(original)

target(modified)["rows"][2][1]["text"] = (
    "MODIFIED CONDITION"
)

must_reject(
    "Modified eligibility condition",
    modified,
)


modified = deepcopy(original)

target(modified)["rows"][2][2]["origin"] = [
    0, 0
]

must_reject(
    "Modified cell provenance",
    modified,
)


modified = deepcopy(original)

target(modified)["table_markup"] += " "

must_reject(
    "Modified original markup",
    modified,
)


modified = deepcopy(original)

target(modified).pop("table_markup")

must_reject(
    "Missing original markup",
    modified,
)


print("E029: 6/6 structural integrity checks passed.")
