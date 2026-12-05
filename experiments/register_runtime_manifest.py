import json
import hashlib

from pathlib import Path

artifact = Path(
    "knowledge/python_asyncio_runtime_observation.json"
)

data = artifact.read_bytes()

manifest = {
    "schema_version": "1.0",
    "artifact": artifact.as_posix(),
    "sha256": hashlib.sha256(data).hexdigest(),
    "experiment": "E015",
    "observed_interpreter": "3.11.9",
    "observed_platform": "Windows",
    "provenance": "Local controlled runtime experiment",
    "independent_authentication": "NOT_ESTABLISHED",
}

Path(
    "knowledge/runtime_evidence_manifest.json"
).write_text(
    json.dumps(manifest, indent=2),
    encoding="utf-8",
)

print(json.dumps(manifest, indent=2))
