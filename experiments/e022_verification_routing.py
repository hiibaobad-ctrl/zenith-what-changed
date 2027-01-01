import json
from pathlib import Path

from atgr.verification_router import VerificationRouter

router = VerificationRouter()

complete = {
    name: "PASS"
    for name in router.COMMON_CHECKS
}


def route(status, contradiction=False):

    return {
        "applicable": True,
        "status": status,
        "contradiction": contradiction,
    }


cases = [
    (
        "semantic_support",
        complete,
        {
            "semantic": route("PASS"),
        },
        "VERIFICATION_OBLIGATIONS_PASSED",
    ),
    (
        "structural_alternative",
        complete,
        {
            "semantic": route("UNKNOWN"),
            "structural": route("PASS"),
        },
        "VERIFICATION_OBLIGATIONS_PASSED",
    ),
    (
        "executable_alternative",
        complete,
        {
            "semantic": route("UNKNOWN"),
            "executable": route("PASS"),
        },
        "VERIFICATION_OBLIGATIONS_PASSED",
    ),
    (
        "contradictory_evidence",
        complete,
        {
            "structural": route("PASS"),
            "semantic": route("FAIL", True),
        },
        "BLOCKED",
    ),
    (
        "runtime_contradiction",
        complete,
        {
            "semantic": route("PASS"),
            "executable": route("FAIL", True),
        },
        "BLOCKED",
    ),
    (
        "incomplete_source",
        {
            **complete,
            "source_integrity": "UNKNOWN",
        },
        {
            "structural": route("PASS"),
        },
        "INCOMPLETE",
    ),
    (
        "incomplete_coverage",
        {
            **complete,
            "evidential_completeness": "UNKNOWN",
        },
        {
            "executable": route("PASS"),
        },
        "INCOMPLETE",
    ),
    (
        "failed_context",
        {
            **complete,
            "contextual_applicability": "FAIL",
        },
        {
            "semantic": route("PASS"),
        },
        "BLOCKED",
    ),
    (
        "no_applicable_route",
        complete,
        {},
        "INCOMPLETE",
    ),
    (
        "all_routes_unresolved",
        complete,
        {
            "semantic": route("UNKNOWN"),
            "structural": route("UNKNOWN"),
        },
        "INCOMPLETE",
    ),
]

reports = []

for name, common, routes, expected in cases:

    result = router.evaluate(common, routes)

    assert result["status"] == expected, (
        name,
        result["status"],
        expected,
    )

    reports.append({
        "case": name,
        "expected": expected,
        "result": result,
    })

    print(
        name,
        "|",
        result["status"],
        "| PASS",
    )

Path(
    "experiments/e022_verification_routing.json"
).write_text(
    json.dumps(reports, indent=2),
    encoding="utf-8",
)

print(f"E022: {len(reports)}/{len(cases)} cases passed.")
