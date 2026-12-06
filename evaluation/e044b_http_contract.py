import json
import hashlib
import inspect
import subprocess
import sys
import threading
import urllib.request

from pathlib import Path
from tempfile import TemporaryDirectory
from http.server import HTTPServer

sys.path.insert(0, str(Path.cwd() / "tests"))

import test_evidence_persistence_lifecycle as lifecycle
import server_v2


def canonical_hash(value):
    raw = json.dumps(
        value,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
    ).encode("utf-8")

    return hashlib.sha256(raw).hexdigest()


def find_handler():
    candidates = [
        cls
        for name, cls in inspect.getmembers(
            server_v2,
            inspect.isclass,
        )
        if cls.__module__ == server_v2.__name__
        and callable(getattr(cls, "do_POST", None))
    ]

    if len(candidates) != 1:
        raise RuntimeError(
            f"Unexpected HTTP handler count: {len(candidates)}"
        )

    return candidates[0]


fixture = lifecycle.TestEvidencePersistenceLifecycle(
    "test_complete_registration"
)

fixture.setUp()

server = None
worker = None
original_registry = server_v2.REGISTRY

try:
    server_v2.REGISTRY = fixture.service

    handler = find_handler()

    server = HTTPServer(
        ("127.0.0.1", 0),
        handler,
    )

    base_url = (
        f"http://127.0.0.1:{server.server_port}"
    )

    worker = threading.Thread(
        target=server.serve_forever,
        daemon=True,
    )

    worker.start()

    opener = urllib.request.build_opener(
        urllib.request.ProxyHandler({})
    )

    def post(route, payload):

        request = urllib.request.Request(
            base_url + route,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json"
            },
            method="POST",
        )

        with opener.open(request, timeout=15) as response:

            return {
                "http_status": response.status,
                "body": json.loads(
                    response.read().decode("utf-8")
                ),
            }

    registration = post(
        "/api/models/register",
        {
            "model": fixture.model,
            "sources": fixture.sources,
        },
    )

    model_id = registration["body"]["model_id"]

    analyze_request = {
        "model_id": model_id,
        "version": "v1",
        "facts": {"platform": "desktop"},
    }

    compare_request = {
        "model_id": model_id,
        "before_version": "v1",
        "after_version": "v2",
        "facts": {"platform": "desktop"},
    }

    source_digest = (
        fixture.model["evidence_manifest"]["S1"]
    )

    snapshot = fixture.service.snapshots.path_for(
        source_digest
    )

    results = {}

    def measure(condition):

        analysis = post(
            "/api/models/analyze",
            analyze_request,
        )

        comparison = post(
            "/api/models/compare",
            compare_request,
        )

        retrieval = post(
            "/api/models/retrieve",
            {
                "model_id": model_id,
                "include_evidence": True,
            },
        )

        results[condition] = {
            "analysis": analysis,
            "comparison": comparison,
            "retrieval": retrieval,
        }

        print("\nCONDITION:", condition)

        for name in ("analysis", "comparison"):

            item = results[condition][name]
            body = item["body"]
            gate = body["evidence_execution_gate"]

            print(
                name,
                "HTTP:", item["http_status"],
                "status:", body["status"],
                "gate:", gate["status"],
                "executed:", body["reasoning_executed"],
            )

    # Complete evidence
    measure("complete")

    # Missing source
    snapshot.unlink()
    measure("missing")

    # Corrupted source
    snapshot.write_bytes(b"Modified evidence.")
    measure("corrupted")

    # Exact recovery
    snapshot.unlink()

    fixture.service.snapshots.put(
        fixture.sources[0]["text"],
        expected_digest=source_digest,
    )

    measure("restored")

    expected = {
        "complete": "PASS",
        "missing": "INCOMPLETE",
        "corrupted": "FAIL",
        "restored": "PASS",
    }

    checks = []

    for condition, state in expected.items():

        for operation in ("analysis", "comparison"):

            response = results[condition][operation]
            body = response["body"]
            gate = body["evidence_execution_gate"]

            allowed = state == "PASS"

            assert response["http_status"] == 200
            assert body["model_id"] == model_id
            assert gate["status"] == state

            assert (
                body["reasoning_executed"] is allowed
            )

            assert (
                gate["factual_acceptance_authorized"]
                is False
            )

            if not allowed:

                assert (
                    body["status"]
                    == "EVIDENCE_EXECUTION_BLOCKED"
                )

                assert body["candidate"] is None

                if operation == "comparison":
                    assert body["before"] is None
                    assert body["after"] is None
                    assert body["knowledge_dna"] is None

            checks.append({
                "condition": condition,
                "operation": operation,
                "passed": True,
            })

    for operation in ("analysis", "comparison"):

        assert (
            results["complete"][operation]
            == results["restored"][operation]
        )

    checkpoint = subprocess.check_output(
        ["git", "rev-parse", "HEAD"],
        text=True,
    ).strip()

    report = {
        "experiment_id": "E044B_HTTP",
        "backend_checkpoint": checkpoint,
        "scope": "Local HTTP integration with synthetic evidence",
        "model_id": model_id,
        "requests": {
            "analysis": analyze_request,
            "comparison": compare_request,
        },
        "registration": registration,
        "conditions": results,
        "checks": checks,
        "summary": {
            "operation_checks": len(checks),
            "passed": sum(c["passed"] for c in checks),
            "degraded_evidence_operations_blocked": 4,
            "restored_responses_equal_baseline": True,
            "factual_acceptance_authorized": False,
        },
        "limitations": [
            "Synthetic controlled model.",
            "Local HTTP integration, not production deployment.",
            "No independent semantic authentication.",
            "Model-wide evidence integrity policy.",
        ],
    }

    output = Path(
        "evaluation/results/e044b_http_contract.json"
    )

    output.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    output.write_bytes(
        json.dumps(
            report,
            indent=2,
            ensure_ascii=False,
        ).encode("utf-8")
    )

    print("\nE044B HTTP VALIDATION COMPLETE")
    print(json.dumps(report["summary"], indent=2))
    print("Backend:", checkpoint)
    print("Report:", output)
    print(
        "SHA256:",
        hashlib.sha256(
            output.read_bytes()
        ).hexdigest(),
    )

finally:

    if server is not None:

        if worker is not None:
            server.shutdown()
            worker.join(timeout=5)

        server.server_close()

    server_v2.REGISTRY = original_registry

    fixture.doCleanups()
