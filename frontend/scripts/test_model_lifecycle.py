import json
import urllib.request
import hashlib

BASE = "http://localhost:5173"

def request(path, payload=None):
    data = None if payload is None else json.dumps(
        payload
    ).encode("utf-8")

    req = urllib.request.Request(
        BASE + path,
        data=data,
        headers={"Content-Type": "application/json"}
    )

    with urllib.request.urlopen(req, timeout=30) as response:
        return json.load(response)

passed = 0
failed = 0
results = {}

def check(name, condition):
    global passed, failed

    if condition:
        passed += 1
        print("[PASS]", name)
    else:
        failed += 1
        print("[FAIL]", name)

    results[name] = bool(condition)

text = (
    "Version 1 supports batch export on desktop. "
    "Version 1 does not support batch export on mobile. "
    "Version 2 supports batch export on desktop and mobile."
)

payload = {
    "domain": "software_export",
    "claim_id": "CLAIM_1796527499145",
    "claim": "Batch export is supported.",
    "attributes": {
        "platform": ["desktop", "mobile"]
    },
    "versions": ["Version 1", "Version 2"],
    "sources": [{
        "source_id": "S1",
        "reference": "Synthetic test documentation",
        "text": text
    }],
    "assertions": []
}

examples = [
    ("A1", "Version 1", "desktop", "SUPPORTED",
     "Version 1 supports batch export on desktop."),
    ("A2", "Version 1", "mobile", "UNSUPPORTED",
     "Version 1 does not support batch export on mobile."),
    ("A3", "Version 2", "desktop", "SUPPORTED",
     "Version 2 supports batch export on desktop and mobile."),
    ("A4", "Version 2", "mobile", "SUPPORTED",
     "Version 2 supports batch export on desktop and mobile.")
]

for aid, version, platform, outcome, quote in examples:
    payload["assertions"].append({
        "assertion_id": aid,
        "version": version,
        "conditions": {"platform": platform},
        "outcome": outcome,
        "source_id": "S1",
        "quote": quote
    })

print("\nZENITH V7 MODEL LIFECYCLE TEST\n")

constructed = request("/api/models/construct", payload)

check(
    "Backend construction",
    constructed.get("status") == "MODEL_PROPOSAL_CONSTRUCTED"
)

model = constructed["model"]
fingerprint = constructed.get("model_sha256")

check(
    "Original visual model fingerprint reproduced",
    fingerprint ==
    "f34fe62a5ee8af5b4649b8262dcd03f30b5046baa6eb2a1f85db3c54de019e7c"
)

check(
    "Expected decision distribution",
    constructed.get("outcome_distribution") == {
        "SUPPORTED": 3,
        "UNSUPPORTED": 1,
        "UNKNOWN": 0,
        "CONFLICT": 0
    }
)

validated = request(
    "/api/models/validate",
    {"model": model}
)

check(
    "Backend structural validation",
    validated.get("status") == "STRUCTURE_VALID"
)

check(
    "Construction and validation identity match",
    fingerprint is not None and
    validated.get("model_sha256") == fingerprint
)

expected_source_hash = hashlib.sha256(
    text.encode("utf-8")
).hexdigest()

check(
    "Source fingerprint independently reproduced",
    model["evidence_manifest"]["S1"] == expected_source_hash
)

for assertion in model["assertion_evidence"]:
    expected = hashlib.sha256(
        assertion["quote"].encode("utf-8")
    ).hexdigest()

    check(
        assertion["assertion_id"] + " quotation fingerprint",
        assertion["quote_sha256"] == expected
    )

registered = request(
    "/api/models/register",
    {"model": model, "sources": payload["sources"]}
)

model_id = registered.get("model_id")

check(
    "Persistent registration",
    registered.get("status") == "MODEL_REGISTERED"
)

check(
    "Registry identity matches compiler fingerprint",
    model_id is not None and model_id == fingerprint
)

retrieved = request(
    "/api/models/retrieve",
    {"model_id": model_id}
)

check(
    "Persistent retrieval",
    retrieved.get("status") == "MODEL_RETRIEVED"
)

check(
    "Registry integrity",
    retrieved.get("integrity") == "PASS"
)

check(
    "Retrieved model equals original model",
    retrieved.get("model") == model
)

check(
    "Retrieved model identity preserved",
    retrieved.get("model_id") == model_id
)

registered_again = request(
    "/api/models/register",
    {"model": retrieved["model"], "sources": payload["sources"]}
)

check(
    "Repeated registration preserves identity",
    registered_again.get("model_id") == model_id
)

analysis_inline = request(
    "/api/models/analyze",
    {
        "model": model,
        "version": "Version 1",
        "facts": {}
    }
)

analysis_registered = request(
    "/api/models/analyze",
    {
        "model_id": model_id,
        "version": "Version 1",
        "facts": {}
    }
)

comparison_inline = request(
    "/api/models/compare",
    {
        "model": model,
        "before_version": "Version 1",
        "after_version": "Version 2",
        "facts": {}
    }
)

comparison_registered = request(
    "/api/models/compare",
    {
        "model_id": model_id,
        "before_version": "Version 1",
        "after_version": "Version 2",
        "facts": {}
    }
)

check(
    "Factual acceptance not automatically authorized",
    constructed.get("acceptance_authorized") is False and
    validated.get("acceptance_authorized") is False and
    retrieved.get("acceptance_authorized") is False
)


for label, preview, stored in (
    ("Contextual", analysis_inline, analysis_registered),
    ("Temporal", comparison_inline, comparison_registered),
):
    inline_gate = preview["evidence_execution_gate"]
    bound_gate = stored["evidence_execution_gate"]
    check(
        label + " preview and registered evidence checks",
        inline_gate["execution_mode"] == "INLINE_MODEL_PREVIEW"
        and inline_gate["status"] == "NOT_CHECKED"
        and bound_gate["execution_mode"] == "REGISTERED_EVIDENCE_BOUND"
        and bound_gate["status"] == "PASS"
        and bound_gate["snapshot_coverage"] == 1
        and bound_gate["evidence_snapshot_report"]["integrity"] == "PASS"
        and all(g["factual_acceptance_authorized"] is False
                and g["reasoning_execution_allowed"] is True
                for g in (inline_gate, bound_gate))
    )


def reasoning_payload(response):
    return {
        key: value
        for key, value in response.items()
        if key not in {"registered_model_used", "evidence_execution_gate"}
    }

check(
    "Inline and registered contextual reasoning equivalent",
    reasoning_payload(analysis_inline) ==
    reasoning_payload(analysis_registered)
    and analysis_inline.get("registered_model_used") is False
    and analysis_registered.get("registered_model_used") is True
)

check(
    "Inline and registered temporal reasoning equivalent",
    reasoning_payload(comparison_inline) ==
    reasoning_payload(comparison_registered)
    and comparison_inline.get("registered_model_used") is False
    and comparison_registered.get("registered_model_used") is True
)

report = {
    "model_id": model_id,
    "tests": results,
    "passed": passed,
    "failed": failed,
    "construction": constructed,
    "validation": validated,
    "registration": registered,
    "retrieval": retrieved,
    "analysis_inline": analysis_inline,
    "analysis_registered": analysis_registered,
    "comparison_inline": comparison_inline,
    "comparison_registered": comparison_registered
}

with open("/tmp/zenith_v7_lifecycle.json", "w") as f:
    json.dump(report, f, indent=2, ensure_ascii=False)

print("\nMODEL ID:", model_id)
print("PASSED:", passed)
print("FAILED:", failed)
print("Report: /tmp/zenith_v7_lifecycle.json")

if failed:
    raise SystemExit(1)
