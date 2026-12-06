import json
from pathlib import Path

from atgr.multi_domain_service import MultiDomainService

service = MultiDomainService()

reports = []

for platform in ("windows", "linux", None):

    result = service.analyze({
        "domain": "python_asyncio",
        "claim_id": "ASYNCIO_SUBPROCESS_SUPPORT",
        "version": "3.11",
        "facts": {
            "platform": platform,
            "event_loop": "default",
        },
    })

    verification = result["multi_route_verification"]

    expected_routes = ["executable"]

    assert result["runtime_evidence"]["coverage"] == 1.0
    assert result["runtime_evidence"]["disagreements"] == 0

    assert result["candidate"] == "SUPPORTED"
    assert verification["status"] == "INCOMPLETE"

    assert verification["successful_routes"] == expected_routes

    assert verification["acceptance_authorized"] is False

    report = {
        "platform": platform,
        "candidate": result["candidate"],
        "runtime_coverage":
            result["runtime_evidence"]["coverage"],
        "verification_status": verification["status"],
        "successful_routes":
            verification["successful_routes"],
    }

    reports.append(report)

    print(json.dumps(report, indent=2))


housing = service.analyze({
    "domain": "beijing_housing",
    "loan_type": "provident_fund",
    "facts": {
        **service.engine.REQUIRED_SCOPE,
        "application_date": "2023-10-31",
        "commercial_record_count": 1,
    },
})

verification = housing["multi_route_verification"]

assert housing["candidate"] == "SECOND_HOME"

assert "structural" in verification["successful_routes"]

assert verification["status"] == "INCOMPLETE"

reports.append({
    "domain": "beijing_housing",
    "candidate": housing["candidate"],
    "verification": verification,
})

Path(
    "experiments/e024_api_verification.json"
).write_text(
    json.dumps(reports, indent=2),
    encoding="utf-8",
)

print("E024: 4/4 operational verification checks passed.")
