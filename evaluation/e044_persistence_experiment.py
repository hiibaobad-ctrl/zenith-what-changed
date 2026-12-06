import copy
import hashlib
import json
import platform
import sys

from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

from atgr.evidence_knowledge_compiler import EvidenceKnowledgeCompiler
from atgr.persistent_knowledge_service import PersistentKnowledgeService


ROOT = Path("evaluation")
PROTOCOL_PATH = ROOT / "protocols/e044_protocol.json"
RESULT_PATH = ROOT / "results/e044_persistence_experiment.json"

protocol = json.loads(
    PROTOCOL_PATH.read_text(encoding="utf-8-sig")
)

if not protocol["pre_registered"]:
    raise RuntimeError("E044 is not preregistered")

if protocol["protocol_status"] != "PRE_REGISTERED_PENDING_EXECUTION":
    raise RuntimeError("Unexpected protocol status")


# --------------------------------------------------
# 1. ORIGINAL SYNTHETIC EXPERIMENTAL MODEL
# --------------------------------------------------

payload = {
    "domain": "synthetic_test",
    "claim_id": "FEATURE",
    "claim": "The feature is available.",
    "attributes": {
        "platform": ["desktop", "mobile"]
    },
    "versions": ["v1", "v2"],
    "sources": [
        {
            "source_id": "S1",
            "reference": "Desktop documentation",
            "text": "Desktop supports the feature."
        },
        {
            "source_id": "S2",
            "reference": "Mobile documentation",
            "text": "Mobile does not support the feature."
        }
    ],
    "assertions": [
        {
            "assertion_id": "A1",
            "version": "v1",
            "conditions": {"platform": "desktop"},
            "outcome": "SUPPORTED",
            "source_id": "S1",
            "quote": "Desktop supports the feature."
        },
        {
            "assertion_id": "A2",
            "version": "v1",
            "conditions": {"platform": "mobile"},
            "outcome": "UNSUPPORTED",
            "source_id": "S2",
            "quote": "Mobile does not support the feature."
        }
    ]
}

compiled = EvidenceKnowledgeCompiler().construct(payload)

model = compiled["model"]
sources = payload["sources"]

# --------------------------------------------------
# 2. EXPERIMENTAL IDENTITY AND FINGERPRINTS
# --------------------------------------------------

def digest(value):
    return hashlib.sha256(
        value.encode("utf-8")
    ).hexdigest()


def canonical_hash(value):
    raw = json.dumps(
        value,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":")
    ).encode("utf-8")

    return hashlib.sha256(raw).hexdigest()


original_identity = canonical_hash(model)

manifest = model["evidence_manifest"]

if len(manifest) != 2:
    raise RuntimeError("Expected exactly two evidence sources")

for source in sources:
    if manifest[source["source_id"]] != digest(source["text"]):
        raise RuntimeError("Original evidence fingerprint mismatch")


# --------------------------------------------------
# 3. IDENTICAL REASONING REQUESTS
# --------------------------------------------------

analysis_request = {
    "version": "v1",
    "facts": {"platform": "desktop"}
}

comparison_request = {
    "before_version": "v1",
    "after_version": "v2",
    "facts": {"platform": "desktop"}
}


# --------------------------------------------------
# 4. EXPERIMENTAL CONDITIONS
# --------------------------------------------------

conditions = [
    "A_COMPLETE_EVIDENCE",
    "B_MISSING_SOURCE",
    "C_CORRUPTED_SOURCE",
    "D_EXACT_SOURCE_RESTORATION"
]

results = []

for condition in conditions:

    print("\n" + "=" * 65)
    print(condition)
    print("=" * 65)

    with TemporaryDirectory(
        prefix="zenith_e044_"
    ) as temporary:

        root = Path(temporary)

        registry_dir = root / "registry"
        evidence_dir = root / "evidence"

        # Each condition gets independent storage.
        service = PersistentKnowledgeService(
            registry_dir,
            evidence_directory=evidence_dir
        )

        # Register the same original model and sources.
        registration = service.register({
            "model": copy.deepcopy(model),
            "sources": copy.deepcopy(sources)
        })

        model_id = registration["model_id"]

        if model_id != original_identity:
            raise RuntimeError("Model identity changed")

        target_digest = manifest["S1"]
        snapshot_path = service.snapshots.path_for(
            target_digest
        )

        intervention = "NONE"

        # B: Remove one original snapshot.
        if condition == "B_MISSING_SOURCE":

            snapshot_path.unlink()
            intervention = "S1_SNAPSHOT_REMOVED"

        # C: Corrupt one original snapshot.
        elif condition == "C_CORRUPTED_SOURCE":

            snapshot_path.write_bytes(
                b"Modified evidence."
            )

            intervention = "S1_SNAPSHOT_CORRUPTED"

        # D: Corrupt, remove and restore the exact source.
        elif condition == "D_EXACT_SOURCE_RESTORATION":

            snapshot_path.write_bytes(
                b"Modified evidence."
            )

            snapshot_path.unlink()

            restoration = service.snapshots.put(
                sources[0]["text"],
                expected_digest=target_digest
            )

            if restoration["integrity"] != "PASS":
                raise RuntimeError("Source restoration failed")

            intervention = "EXACT_ORIGINAL_SOURCE_RESTORED"

        # Reinstantiate the service after intervention.
        reopened = PersistentKnowledgeService(
            registry_dir,
            evidence_directory=evidence_dir
        )

        # Retrieve original model and evidence.
        retrieval = reopened.retrieve({
            "model_id": model_id,
            "include_evidence": True
        })

        # Registered-model contextual analysis.
        analysis = reopened.analyze({
            **analysis_request,
            "model_id": model_id
        })

        # Registered-model temporal comparison.
        comparison = reopened.compare({
            **comparison_request,
            "model_id": model_id
        })

        report = retrieval["evidence_snapshot_report"]

        # --------------------------------------------------
        # 5. IDENTITY AND EXECUTION VALIDATION
        # --------------------------------------------------

        retrieved_identity = canonical_hash(
            retrieval["model"]
        )

        if retrieved_identity != model_id:
            raise RuntimeError("Retrieved model identity mismatch")

        if analysis["model_id"] != model_id:
            raise RuntimeError("Analysis model identity mismatch")

        if comparison["model_id"] != model_id:
            raise RuntimeError("Comparison model identity mismatch")

        if not analysis["registered_model_used"]:
            raise RuntimeError("Analysis did not use registered model")

        if not comparison["registered_model_used"]:
            raise RuntimeError("Comparison did not use registered model")

        if retrieval["model_integrity"] != "PASS":
            raise RuntimeError("Model integrity failure")

        # --------------------------------------------------
        # 6. ORIGINAL SOURCE RESTORATION VALIDATION
        # --------------------------------------------------

        restored_sources = {
            item["source_id"]: item["text"]
            for item in report["sources"]
            if "text" in item
        }

        restored_source_count = len(restored_sources)

        for source_id, text in restored_sources.items():

            original = next(
                s["text"]
                for s in sources
                if s["source_id"] == source_id
            )

            if text != original:
                raise RuntimeError(
                    f"Restored source mismatch: {source_id}"
                )

        # --------------------------------------------------
        # 7. ACCEPTANCE AUTHORIZATION SAFEGUARD
        # --------------------------------------------------

        def collect_authorizations(value):

            found = []

            if isinstance(value, dict):

                for key, item in value.items():

                    if key == "acceptance_authorized":
                        found.append(item)

                    found.extend(
                        collect_authorizations(item)
                    )

            elif isinstance(value, list):

                for item in value:
                    found.extend(
                        collect_authorizations(item)
                    )

            return found

        authorization_values = collect_authorizations({
            "retrieval": retrieval,
            "analysis": analysis,
            "comparison": comparison
        })

        if not authorization_values:
            raise RuntimeError(
                "No explicit authorization fields found"
            )

        if any(value is not False for value in authorization_values):
            raise RuntimeError(
                "Unexpected factual acceptance authorization"
            )

        # --------------------------------------------------
        # 8. SAVE CONDITION RESULTS
        # --------------------------------------------------

        record = {
            "condition": condition,
            "intervention": intervention,

            "model_id": model_id,
            "model_identity_preserved": (
                retrieved_identity == original_identity
            ),

            "retrieval": {
                "status": retrieval["status"],
                "model_integrity": retrieval["model_integrity"],
                "evidence_integrity": retrieval["evidence_integrity"],
                "overall_integrity": retrieval["integrity"],
                "integrity_scope": retrieval["integrity_scope"],
                "snapshot_status": report["status"],
                "snapshot_coverage": report["snapshot_coverage"],
                "source_count": report["source_count"],
                "available_count": report["available_count"],
                "missing_count": report["missing_count"],
                "invalid_count": report["invalid_count"],
                "restored_source_count": restored_source_count
            },

            "analysis": {
                "registered_model_used": analysis["registered_model_used"],
                "model_id": analysis["model_id"],
                "response": analysis,
                "response_sha256": canonical_hash(analysis)
            },

            "comparison": {
                "registered_model_used": comparison["registered_model_used"],
                "model_id": comparison["model_id"],
                "response": comparison,
                "response_sha256": canonical_hash(comparison)
            },

            "authorization_values": authorization_values,
            "factual_acceptance_authorized": False
        }

        results.append(record)

        print("Model identity: PASS")
        print("Evidence integrity:", retrieval["evidence_integrity"])
        print("Snapshot coverage:", report["snapshot_coverage"])
        print("Registered analysis: PASS")
        print("Temporal comparison: PASS")
        print("Restored sources:", restored_source_count)
        print("Factual authorization: FALSE")


# --------------------------------------------------
# 9. CROSS-CONDITION SCIENTIFIC COMPARISON
# --------------------------------------------------

baseline = results[0]

analysis_hash = baseline["analysis"]["response_sha256"]
comparison_hash = baseline["comparison"]["response_sha256"]

for result in results:

    result["analysis_equivalent"] = (
        result["analysis"]["response_sha256"] == analysis_hash
    )

    result["temporal_comparison_equivalent"] = (
        result["comparison"]["response_sha256"] == comparison_hash
    )

    if not result["model_identity_preserved"]:
        raise RuntimeError("Model identity invariant failed")

    if not result["analysis_equivalent"]:
        raise RuntimeError("Analysis equivalence failed")

    if not result["temporal_comparison_equivalent"]:
        raise RuntimeError("Temporal comparison equivalence failed")


expected_integrity = {
    "A_COMPLETE_EVIDENCE": "PASS",
    "B_MISSING_SOURCE": "INCOMPLETE",
    "C_CORRUPTED_SOURCE": "FAIL",
    "D_EXACT_SOURCE_RESTORATION": "PASS"
}

for result in results:

    observed = result["retrieval"]["evidence_integrity"]
    expected = expected_integrity[result["condition"]]

    if observed != expected:
        raise RuntimeError(
            f"Unexpected integrity in {result['condition']}: {observed}"
        )


# --------------------------------------------------
# 10. EXPERIMENTAL SUMMARY
# --------------------------------------------------

summary = {
    "condition_count": len(results),

    "model_identity_consistent": all(
        r["model_identity_preserved"] for r in results
    ),

    "analysis_equivalent_across_conditions": all(
        r["analysis_equivalent"] for r in results
    ),

    "temporal_comparison_equivalent_across_conditions": all(
        r["temporal_comparison_equivalent"] for r in results
    ),

    "integrity_transitions": {
        r["condition"]: r["retrieval"]["evidence_integrity"]
        for r in results
    },

    "all_registered_model_executions": all(
        r["analysis"]["registered_model_used"]
        and r["comparison"]["registered_model_used"]
        for r in results
    ),

    "factual_acceptance_authorized": any(
        r["factual_acceptance_authorized"]
        for r in results
    )
}

output = {
    "experiment_id": "E044",
    "title": protocol["title"],
    "protocol_status": protocol["protocol_status"],
    "execution_status": "COMPLETED_WITH_ALL_ASSERTIONS_PASS",
    "executed_at": datetime.now(timezone.utc).isoformat(),

    "backend_checkpoint": protocol["backend_checkpoint"],
    "protocol_sha256": hashlib.sha256(
        PROTOCOL_PATH.read_bytes()
    ).hexdigest(),

    "original_model_id": original_identity,
    "original_evidence_manifest": manifest,

    "environment": {
        "platform": platform.platform(),
        "python": sys.version,
    },

    "summary": summary,
    "conditions": results,

    "limitations": protocol["limitations"]
}

RESULT_PATH.parent.mkdir(
    parents=True,
    exist_ok=True
)

RESULT_PATH.write_text(
    json.dumps(
        output,
        indent=2,
        ensure_ascii=False
    ),
    encoding="utf-8"
)

print("\n" + "=" * 65)
print("E044 EXPERIMENTAL SUMMARY")
print("=" * 65)

print(json.dumps(summary, indent=2))

print("\nResults:", RESULT_PATH)

print(
    "Results SHA256:",
    hashlib.sha256(
        RESULT_PATH.read_bytes()
    ).hexdigest()
)

print("\nE044 EXECUTION COMPLETE")
