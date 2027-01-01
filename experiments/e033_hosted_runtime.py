import json

from atgr.software_reasoner import SoftwareReasoner

engine = SoftwareReasoner()

cases = [
    ("3.11", "windows", 1.0, 2),
    ("3.11", "linux", 1.0, 1),
    ("3.11", None, 1.0, 3),
    ("3.7", None, 0.0, 0),
]

for version, platform, coverage, count in cases:

    result = engine.analyze(
        version,
        {
            "platform": platform,
            "event_loop": "default",
        },
    )

    runtime = result["runtime_evidence"]

    assert runtime["coverage"] == coverage
    assert runtime["recorded_run_observations"] == count
    assert runtime["disagreements"] == 0

    print(json.dumps({
        "version": version,
        "platform": platform,
        "candidate": result["candidate"],
        "coverage": runtime["coverage"],
        "unique_matching_contexts":
            runtime["matched_contexts"],
        "recorded_observations":
            runtime["recorded_run_observations"],
    }, indent=2))

print("E033: 4/4 hosted runtime integration checks passed.")
