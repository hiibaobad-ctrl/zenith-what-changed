import json
import hashlib
import itertools
import subprocess

from pathlib import Path
from tempfile import TemporaryDirectory
from datetime import datetime, timezone

from atgr.evidence_knowledge_compiler import EvidenceKnowledgeCompiler
from atgr.persistent_knowledge_service import PersistentKnowledgeService


ROOT = Path("evaluation")

VERSIONS = ["3.34.1", "3.35.0", "3.45.1"]

CONTEXTS = [
    "ordinary",
    "primary_key",
    "unique",
    "indexed",
    "view_dependency",
    "trigger_dependency",
]

# Manually authored documentation summaries.
# These are not verbatim official-document snapshots.

sources = [
    {
        "source_id": "DOC_RELEASE",
        "reference": (
            "https://sqlite.org/releaselog/3_35_0.html"
        ),
        "text": (
            "SQLite introduced ALTER TABLE DROP COLUMN "
            "in version 3.35.0. Earlier releases did not "
            "provide this operation."
        ),
    },
    {
        "source_id": "DOC_STRUCTURE",
        "reference": (
            "https://www.sqlite.org/lang_altertable.html"
        ),
        "text": (
            "An ordinary column without structural "
            "dependencies can be removed. "
            "A primary-key column cannot be removed. "
            "A uniquely constrained column cannot be removed. "
            "An indexed column cannot be removed. "
            "A column explicitly referenced by a view "
            "cannot be removed. "
            "A column explicitly referenced by a trigger "
            "cannot be removed."
        ),
    },
]

rules = {
    "ordinary": (
        "SUPPORTED",
        "An ordinary column without structural "
        "dependencies can be removed.",
    ),
    "primary_key": (
        "UNSUPPORTED",
        "A primary-key column cannot be removed.",
    ),
    "unique": (
        "UNSUPPORTED",
        "A uniquely constrained column cannot be removed.",
    ),
    "indexed": (
        "UNSUPPORTED",
        "An indexed column cannot be removed.",
    ),
    "view_dependency": (
        "UNSUPPORTED",
        "A column explicitly referenced by a view "
        "cannot be removed.",
    ),
    "trigger_dependency": (
        "UNSUPPORTED",
        "A column explicitly referenced by a trigger "
        "cannot be removed.",
    ),
}

assertions = []

for version, context in itertools.product(
    VERSIONS, CONTEXTS
):

    if version == "3.34.1":

        outcome = "UNSUPPORTED"

        source_id = "DOC_RELEASE"

        quote = (
            "Earlier releases did not "
            "provide this operation."
        )

    else:

        outcome, quote = rules[context]
        source_id = "DOC_STRUCTURE"

    assertions.append({
        "assertion_id": f"A{len(assertions)+1:03d}",
        "version": version,
        "conditions": {
            "column_context": context
        },
        "outcome": outcome,
        "source_id": source_id,
        "quote": quote,
    })

payload = {
    "domain": "sqlite_schema_evolution",
    "claim_id": "SQLITE_DROP_COLUMN_SUPPORT",
    "claim": (
        "SQLite permits the tested ALTER TABLE "
        "DROP COLUMN operation."
    ),
    "attributes": {
        "column_context": CONTEXTS,
    },
    "versions": VERSIONS,
    "sources": sources,
    "assertions": assertions,
}

protocol = {
    "experiment_id": "E045B",
    "title": "Documentation-to-Execution Validation",
    "knowledge_input": (
        "Manually encoded official documentation summaries"
    ),
    "reference_outcomes": (
        "New runtime execution after prediction freeze"
    ),
    "versions": VERSIONS,
    "contexts": CONTEXTS,
    "case_count": 18,
    "hypotheses": [
        "Documentation-derived predictions agree with "
        "actual runtime behavior.",
        "Temporal adaptation identifies the introduction "
        "of DROP COLUMN.",
        "Contextual reasoning distinguishes ordinary columns "
        "from structurally constrained columns.",
    ],
    "runtime_success_definition": (
        "Statement completes and the target column "
        "is absent from the resulting schema."
    ),
    "runtime_rejection_definition": (
        "Statement fails and the original schema "
        "remains unchanged."
    ),
    "unexpected_runtime_behavior": (
        "Record separately without manually changing labels."
    ),
    "limitations": [
        "Small developer-designed same-domain experiment.",
        "Documentation summaries are manually encoded.",
        "Current structural rules are extrapolated to "
        "historical implementations.",
        "No independent human annotation.",
        "Quotation fidelity applies to stored summaries, "
        "not original webpage text.",
        "No claim of independent LLM extraction accuracy.",
    ],
}

def write_json(path, value):

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    path.write_bytes(
        (
            json.dumps(
                value,
                indent=2,
                ensure_ascii=False,
            ) + "\n"
        ).encode("utf-8")
    )


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


compiled = EvidenceKnowledgeCompiler().construct(payload)

model = compiled["model"]

predictions = []

with TemporaryDirectory(
    prefix="zenith_e045b_"
) as directory:

    service = PersistentKnowledgeService(
        Path(directory) / "registry",
        evidence_directory=Path(directory) / "evidence",
    )

    registration = service.register({
        "model": model,
        "sources": sources,
    })

    model_id = registration["model_id"]

    assert registration["integrity"] == "PASS"

    for version, context in itertools.product(
        VERSIONS, CONTEXTS
    ):

        response = service.analyze({
            "model_id": model_id,
            "version": version,
            "facts": {
                "column_context": context
            },
        })

        assert response["reasoning_executed"]
        assert response["registered_model_used"]

        assert (
            response["evidence_execution_gate"]["status"]
            == "PASS"
        )

        assert (
            response["independent_acceptance_authorized"]
            is False
        )

        candidate = response.get("candidate")

        prediction = (
            candidate
            if candidate in {
                "SUPPORTED",
                "UNSUPPORTED",
            }
            else "ABSTAIN"
        )

        predictions.append({
            "id": f"E045B-{len(predictions)+1:03d}",
            "version": version,
            "context": context,
            "prediction": prediction,
            "response": response,
        })

        print(version, context, prediction)


protocol_path = (
    ROOT / "protocols/e045b_protocol.json"
)

model_path = (
    ROOT / "datasets/e045b_documentation_model.json"
)

prediction_path = (
    ROOT / "results/e045b_frozen_predictions.json"
)

write_json(protocol_path, protocol)

write_json(model_path, {
    "construction_payload": payload,
    "compiled": compiled,
})

write_json(prediction_path, {
    "experiment_id": "E045B",
    "created_at": datetime.now(timezone.utc).isoformat(),
    "backend_checkpoint": "a152074",
    "execution_checkpoint": subprocess.check_output(
        ["git", "rev-parse", "HEAD"],
        text=True,
    ).strip(),
    "model_id": model_id,
    "prediction_count": len(predictions),
    "predictions": predictions,
    "runtime_results_available": False,
})

freeze_path = (
    ROOT / "results/e045b_prediction_freeze.json"
)

write_json(freeze_path, {
    "experiment_id": "E045B",
    "status": "PREDICTIONS_FROZEN_BEFORE_RUNTIME_EXECUTION",
    "artifacts": {
        path.as_posix(): sha(path)
        for path in (
            protocol_path,
            model_path,
            prediction_path,
        )
    },
})

print("\nE045B PREDICTION FREEZE COMPLETE")
print("Predictions:", len(predictions))
print("Model ID:", model_id)
print("Freeze SHA256:", sha(freeze_path))
