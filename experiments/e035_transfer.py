import hashlib
import json
import subprocess
from pathlib import Path
from atgr.context_engine import ContextDecisionEngine

MODEL = Path("knowledge/us_dst_transfer.json")
REPORT = Path("experiments/e035_transfer_results.json")
PIN = "97342c204dc36777e1b3be18f6c7cce423138f6da70339ce5bb06ec6e9690ba1"


def run():
    if REPORT.exists():
        raise RuntimeError("E035 report already exists; preserve it")
    raw = MODEL.read_bytes()
    if hashlib.sha256(raw).hexdigest() != PIN:
        raise ValueError("Frozen transfer model fingerprint changed")
    changed = subprocess.check_output([
        "git", "diff", "ac911fc", "--", "atgr/context_engine.py",
        "atgr/decision_granules.py", "atgr/reducts.py"
    ], text=True).strip()
    if changed:
        raise RuntimeError("Mathematical core differs from reference commit")
    model = json.loads(raw)
    engine = ContextDecisionEngine(model["attributes"], model["versions"], model["admissible"])
    # Explicit reference labels, not derived from the imported decision rows.
    # Cross-checked against IANA timezone behavior in the assistant environment.
    reference = {
        "2006": [False, False, True, False],
        "2007": [False, True, True, True],
    }
    days = ["01-15", "03-20", "07-01", "11-01"]
    rows = []
    def check(label, year, facts, status, candidate=None, missing=None):
        result = engine.analyze(year, facts)
        ok = (result.get("status") == status and result.get("candidate") == candidate
              and result.get("missing_fields", []) == (missing or []))
        rows.append({"id": label, "version": year, "facts": facts,
                     "expected_status": status, "expected_candidate": candidate,
                     "expected_missing_fields": missing or [], "passed": ok, "result": result})
        print(label, "PASS" if ok else "FAIL")
    for year, values in reference.items():
        for day, active in zip(days, values):
            for loc in ("new_york", "honolulu"):
                expected = "SUPPORTED" if active and loc == "new_york" else "UNSUPPORTED"
                check(f"FULL-{year}-{day}-{loc}", year, {"location": loc, "calendar_date": day},
                      "MODEL_SUPPORTED_CANDIDATE", expected)
            check(f"PARTIAL-{year}-{day}", year, {"calendar_date": day},
                  "ASK" if active else "MODEL_SUPPORTED_CANDIDATE",
                  None if active else "UNSUPPORTED", ["location"] if active else [])
    check("BOUNDARY-unknown-location", "2007", {"location": "london"}, "INVALID_CONTEXT")
    check("BOUNDARY-unknown-date", "2007", {"calendar_date": "03-21"}, "INVALID_CONTEXT")
    check("BOUNDARY-unknown-field", "2007", {"city": "new_york"}, "INVALID_CONTEXT")
    check("BOUNDARY-unknown-version", "2008", {}, "UNSUPPORTED_VERSION")
    # Compare immediate questions under fixed partial facts, not global necessity.
    transitions = []
    for day in days:
        before = engine.analyze("2006", {"calendar_date": day})
        after = engine.analyze("2007", {"calendar_date": day})
        newly_requested = sorted(set(after.get("missing_fields", [])) - set(before.get("missing_fields", [])))
        expected = ["location"] if day in ("03-20", "11-01") else []
        transitions.append({"date": day, "newly_requested": newly_requested,
                            "expected": expected, "passed": newly_requested == expected})
    # Use the existing global rough-set comparison, not a made-up compare method.
    reducts = engine.compare_versions("2006", "2007")
    passed = sum(r["passed"] for r in rows) + sum(r["passed"] for r in transitions)
    total = len(rows) + len(transitions)
    report = {"experiment": "E035", "engine_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
              "model_sha256": PIN, "core_reference_commit": "ac911fc", "core_changed": False,
              "evaluation_type": "CONTROLLED_CROSS_DOMAIN_TRANSFER", "independent_blinded": False,
              "reference": "Explicit labels cross-checked against timezone database; limited historical dates and cities",
              "summary": {"passed": passed, "total": total, "fully_specified": 16, "partial": 8, "boundary": 4, "temporal": 4},
              "results": rows, "temporal_transitions": transitions, "global_reduct_comparison": reducts}
    REPORT.write_bytes(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False).encode("utf-8"))
    print(json.dumps(report["summary"], indent=2))
    print("Temporal transitions:", json.dumps(transitions))
    print("Saved", REPORT)
    if passed != total:
        raise SystemExit(1)


if __name__ == "__main__":
    run()
