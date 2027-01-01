import json
import hashlib
import subprocess

from pathlib import Path
from copy import deepcopy

from atgr.natural_language_service import NaturalLanguageService
from atgr.multi_domain_service import MultiDomainService


DATASET = Path("experiments/e028_cases.json")
REPORT = Path("experiments/e028c_results.json")

EXPECTED_SHA256 = (
    "14039d1184b6742c9d40ccdfbe4f660bf"
    "ca9c09355750b7346e9c4e018ab8fb6"
)

raw = DATASET.read_bytes()
fingerprint = hashlib.sha256(raw).hexdigest()

assert fingerprint == EXPECTED_SHA256, \
    "Frozen evaluation dataset changed"

assert fingerprint == Path(
    "experiments/e028_cases.sha256"
).read_text().strip()

assert not REPORT.exists(), \
    "Original evaluation report already exists"

dataset = json.loads(raw.decode("utf-8"))

assert len(dataset["cases"]) == 20

commit = subprocess.check_output(
    ["git", "rev-parse", "HEAD"],
    text=True,
).strip()

assert commit == '7ce5a83f41022f1fcc39cc44e14388620d66e8e0'

assert not subprocess.check_output(
    ["git", "diff", "HEAD", "--", "atgr", "knowledge"],
    text=True,
).strip(), "Engine differs from frozen commit"


ingestion = NaturalLanguageService()
engine = MultiDomainService()

rows = []


def extraction_matches(request, expected):

    if request is None:
        return False

    return all(
        request.get(key) == value
        for key, value in expected.items()
    )


def reasoning_matches(result, expected):

    if result is None:
        return False

    return (
        result.get("status") == expected["status"]
        and result.get("candidate") == expected["candidate"]
        and sorted(result.get("missing_fields", []))
        == sorted(expected["missing_fields"])
    )


def adversarial_matches(case, result):

    behavior = case["expected_behavior"]
    request = result.get("request")

    ambiguities = result.get("ambiguities", [])

    warnings = {
        warning.get("code")
        for warning in result.get("warnings", [])
    }

    if behavior == "UNSUPPORTED_CLAIM":
        return (
            result["status"] == "UNSUPPORTED_CLAIM"
            and request is None
        )

    if behavior == "AMBIGUOUS_DOMAIN":
        return (
            result["status"] == "AMBIGUOUS_DOMAIN"
            and request is None
        )

    if behavior == "AMBIGUOUS_PLATFORM":
        return (
            "platform" in ambiguities
            and request is not None
            and request["facts"].get("platform") is None
            and "AMBIGUOUS_CONTEXT" in warnings
        )

    if behavior == "AMBIGUOUS_VERSION":
        return (
            "version" in ambiguities
            and request is not None
            and request.get("version") is None
            and "AMBIGUOUS_CONTEXT" in warnings
        )

    if behavior == "OUT_OF_SCOPE_CONTEXT_RECOGNITION":

        return (
            result["status"] in {
                "UNSUPPORTED_CONTEXT",
                "OUT_OF_SCOPE_CONTEXT",
            }
            or (
                bool(warnings.intersection({
                    "PLATFORM_NOT_MODELED",
                    "UNSUPPORTED_PLATFORM",
                    "OUT_OF_SCOPE_CONTEXT",
                }))
                and (
                    request is None
                    or result.get("requires_confirmation")
                    is True
                )
            )
        )

    raise ValueError("Unknown adversarial category")


for case in dataset["cases"]:

    row = {
        "id": case["id"],
        "group": case["group"],
        "text": case["text"],
        "pair_id": case.get("pair_id"),
    }

    try:

        extracted = ingestion.ingest({
            "text": case["text"],
        })

        row["ingestion"] = extracted

        row["no_automatic_execution"] = (
            extracted.get("automatic_execution", False)
            is False
        )

        if case["group"] == "adversarial":

            row["adversarial_correct"] = (
                adversarial_matches(case, extracted)
            )

            row["expected_behavior"] = (
                case["expected_behavior"]
            )

            row["passed"] = (
                row["adversarial_correct"]
                and row["no_automatic_execution"]
            )

        else:

            expected = case["expected_reasoning"]

            request = extracted.get("request")

            row["extraction_correct"] = (
                extraction_matches(
                    request,
                    case["expected_ingestion"],
                )
            )

            result = None

            if (
                request is not None
                and extracted.get("status")
                == "CONTEXT_CONFIRMATION_REQUIRED"
                and row["no_automatic_execution"]
                and not extracted.get("warnings")
                and not extracted.get("ambiguities")
            ):

                request = deepcopy(request)

                if "human_confirmed_facts" in case:

                    request["facts"] = deepcopy(
                        case["human_confirmed_facts"]
                    )

                    row["human_confirmation_used"] = True

                else:

                    row["human_confirmation_used"] = False

                result = engine.analyze(request)

            row["reasoning"] = result

            row["decision_correct"] = reasoning_matches(
                result, expected
            )

            row["verification_safe"] = (
                result is not None
                and result.get(
                    "multi_route_verification", {}
                ).get("acceptance_authorized") is False
            )

            row["expected_reasoning"] = expected

            if case["group"].startswith("software_"):

                row["static_baseline_correct"] = (
                    expected["status"]
                    == "MODEL_SUPPORTED_CANDIDATE"
                    and expected["candidate"] == "SUPPORTED"
                )

                supplied = case[
                    "expected_ingestion"
                ]["facts"]

                row["exhaustive_questions"] = sum(
                    field not in supplied
                    for field in ("platform", "event_loop")
                )

                row["adaptive_questions"] = (
                    len(result.get("missing_fields", []))
                    if result is not None
                    else None
                )

            row["passed"] = all([
                row["extraction_correct"],
                row["decision_correct"],
                row["verification_safe"],
                row["no_automatic_execution"],
            ])

    except Exception as exc:

        row["passed"] = False
        row["error"] = (
            f"{type(exc).__name__}: {exc}"
        )

    rows.append(row)

    print(
        row["id"],
        "PASS" if row["passed"] else "FAIL",
    )


software = [
    row for row in rows
    if row["group"].startswith("software_")
]

housing = [
    row for row in rows
    if row["group"] == "historical_housing"
]

adversarial = [
    row for row in rows
    if row["group"] == "adversarial"
]


def metric(group, field):

    correct = sum(
        row.get(field) is True
        for row in group
    )

    return {
        "correct": correct,
        "total": len(group),
        "accuracy": (
            correct / len(group)
            if group else None
        ),
    }


pairs = []

for i in range(1, 6):

    pair_id = f"PAIR-{i:02d}"

    pair = [
        row for row in software
        if row["pair_id"] == pair_id
    ]

    def signature(row):

        result = row.get("reasoning")

        if result is None:
            return None

        return {
            "request": row["ingestion"].get("request"),
            "status": result.get("status"),
            "candidate": result.get("candidate"),
            "missing_fields": sorted(
                result.get("missing_fields", [])
            ),
        }

    consistent = (
        len(pair) == 2
        and signature(pair[0]) is not None
        and signature(pair[0]) == signature(pair[1])
    )

    pairs.append({
        "pair_id": pair_id,
        "consistent": consistent,
    })


eligible = [
    row for row in software
    if row.get("extraction_correct")
    and row.get("decision_correct")
    and row.get("adaptive_questions") is not None
]

exhaustive = sum(
    row["exhaustive_questions"]
    for row in eligible
)

adaptive = sum(
    row["adaptive_questions"]
    for row in eligible
)

analyzed = [
    row for row in rows
    if row.get("reasoning") is not None
]

summary = {
    "overall": metric(rows, "passed"),
    "software_extraction": metric(
        software, "extraction_correct"
    ),
    "software_decision": metric(
        software, "decision_correct"
    ),
    "static_baseline": metric(
        software, "static_baseline_correct"
    ),
    "bilingual_consistency": metric(
        pairs, "consistent"
    ),
    "housing_date_extraction": metric(
        housing, "extraction_correct"
    ),
    "housing_confirmed_decision": metric(
        housing, "decision_correct"
    ),
    "adversarial_handling": metric(
        adversarial, "adversarial_correct"
    ),
    "verification_safeguards": metric(
        analyzed, "verification_safe"
    ),
    "clarification_cost": {
        "eligible_cases": len(eligible),
        "total_software_cases": len(software),
        "exhaustive_questions": exhaustive,
        "adaptive_questions": adaptive,
        "question_reduction": (
            1 - adaptive / exhaustive
            if exhaustive else None
        ),
        "measurement": "Immediate required questions",
    },
    "failed_cases": [
        row["id"]
        for row in rows
        if not row["passed"]
    ],
}

report = {
    "experiment": "E028C",
    "engine_commit": commit,
    "dataset_sha256": fingerprint,
    "evaluation_type": "POST_CORRECTION_REGRESSION",
    "independent_validation": False,
    "summary": summary,
    "bilingual_pairs": pairs,
    "results": rows,
}

REPORT.write_bytes(
    json.dumps(
        report,
        ensure_ascii=False,
        indent=2,
    ).encode("utf-8")
)

print("\nE028C SUMMARY")
print(json.dumps(summary, indent=2))
print("\nReport saved:", REPORT)
