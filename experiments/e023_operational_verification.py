import json

from pathlib import Path

from atgr.historical_reasoner import HistoricalReasoner
from atgr.software_reasoner import SoftwareReasoner
from atgr.evidence_adapter import EvidenceAdapter


adapter = EvidenceAdapter()
housing = HistoricalReasoner()
software = SoftwareReasoner()

reports = []

cases = [
    (
        "housing_old",
        "beijing_housing",
        housing.analyze({
            **housing.REQUIRED_SCOPE,
            "application_date": "2023-10-31",
            "commercial_record_count": 1,
        }),
    ),
    (
        "housing_new",
        "beijing_housing",
        housing.analyze({
            **housing.REQUIRED_SCOPE,
            "application_date": "2023-11-01",
            "commercial_record_count": None,
        }),
    ),
    (
        "software_observed",
        "python_asyncio",
        software.analyze(
            "3.11",
            {
                "platform": "windows",
                "event_loop": "default",
            },
        ),
    ),
    (
        "software_partial",
        "python_asyncio",
        software.analyze(
            "3.11",
            {"event_loop": "default"},
        ),
    ),
    (
        "software_historical",
        "python_asyncio",
        software.analyze(
            "3.7",
            {
                "platform": "windows",
                "event_loop": "default",
            },
        ),
    ),
]

for name, domain, result in cases:

    verification = adapter.evaluate(domain, result)

    assert verification["all_checks_passed"] is False

    reports.append({
        "case": name,
        "candidate": result.get("candidate"),
        "verification": verification,
    })

    print(json.dumps({
        "case": name,
        "candidate": result.get("candidate"),
        "verification_status": verification["status"],
        "successful_routes":
            verification["successful_routes"],
        "unresolved_checks":
            verification["unresolved_common_checks"],
    }, indent=2))

Path(
    "experiments/e023_operational_verification.json"
).write_text(
    json.dumps(reports, indent=2),
    encoding="utf-8",
)

print("E023 completed.")
