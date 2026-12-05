import json

from atgr.multi_domain_service import MultiDomainService

service = MultiDomainService()

cases = [
    ("2023-10-31", 0, "FIRST_HOME", "PASS"),
    ("2023-10-31", 1, "SECOND_HOME", "PASS"),
    ("2023-10-31", 2, "NOT_GRANTED", "UNKNOWN"),
    ("2023-11-01", None, "FIRST_HOME", "UNKNOWN"),
]

for day, count, expected, semantic_status in cases:

    result = service.analyze({
        "domain": "beijing_housing",
        "loan_type": "provident_fund",
        "facts": {
            **service.engine.REQUIRED_SCOPE,
            "application_date": day,
            "commercial_record_count": count,
        },
    })

    verification = result["multi_route_verification"]

    semantic = verification["routes"]["semantic"]

    assert result["candidate"] == expected
    assert semantic["status"] == semantic_status
    assert semantic["binding_matched"] is True

    assert verification["status"] == "INCOMPLETE"
    assert verification["acceptance_authorized"] is False

    print(json.dumps({
        "date": day,
        "records": count,
        "candidate": result["candidate"],
        "semantic": semantic["status"],
        "diagnostic": semantic["diagnostic_status"],
        "successful_routes":
            verification["successful_routes"],
        "overall_verification":
            verification["status"],
    }, indent=2))

print("E030B: 4/4 operational semantic binding checks passed.")
