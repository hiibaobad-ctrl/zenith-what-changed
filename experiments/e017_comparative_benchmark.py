import json
from itertools import combinations
from pathlib import Path
from collections import Counter

from atgr.context_engine import ContextDecisionEngine
from atgr.historical_reasoner import HistoricalReasoner


def subsets(fields):

    for size in range(len(fields) + 1):

        yield from combinations(fields, size)


def majority(rows):

    counts = Counter(
        row["outcome"] for row in rows
    )

    if not counts:
        return None

    best = max(counts.values())

    winners = [
        outcome
        for outcome, count in counts.items()
        if count == best
    ]

    return winners[0] if len(winners) == 1 else None


def adaptive(core, version, observed, truth):

    facts = dict(observed)
    questions = 0

    for _ in range(len(core.attributes) + 1):

        result = core.analyze(version, facts)

        if result["status"] != "ASK":

            return result.get("candidate"), questions

        fields = result.get("missing_fields", [])

        if len(fields) != 1:
            return None, questions

        field = fields[0]

        if field in facts:
            raise RuntimeError("Repeated clarification")

        facts[field] = truth[field]

        questions += 1

    return None, questions


def benchmark(name, core, old_version):

    metrics = {
        method: {
            "cases": 0,
            "answered": 0,
            "correct": 0,
            "incorrect": 0,
            "questions": 0,
        }
        for method in (
            "static",
            "version_majority",
            "exhaustive",
            "ATGR",
        )
    }

    fields = list(core.attributes)

    for version, rows in core.versions.items():

        for truth in rows:

            expected = truth["outcome"]

            for known in subsets(fields):

                observed = {
                    field: truth[field]
                    for field in known
                }

                compatible_old = [
                    row
                    for row in core.versions[old_version]
                    if all(
                        row[field] == value
                        for field, value in observed.items()
                    )
                ]

                compatible_current = [
                    row
                    for row in rows
                    if all(
                        row[field] == value
                        for field, value in observed.items()
                    )
                ]

                complete_facts = {
                    field: truth[field]
                    for field in fields
                }

                exhaustive_result = core.analyze(
                    version, complete_facts
                )

                predictions = {
                    "static": (
                        majority(compatible_old),
                        0,
                    ),
                    "version_majority": (
                        majority(compatible_current),
                        0,
                    ),
                    "exhaustive": (
                        exhaustive_result["candidate"],
                        len(fields) - len(known),
                    ),
                    "ATGR": adaptive(
                        core, version, observed, truth
                    ),
                }

                for method, (prediction, questions) in predictions.items():

                    record = metrics[method]

                    record["cases"] += 1
                    record["questions"] += questions

                    if prediction is not None:

                        record["answered"] += 1

                        if prediction == expected:
                            record["correct"] += 1
                        else:
                            record["incorrect"] += 1

    for record in metrics.values():

        record["accuracy"] = (
            record["correct"] / record["answered"]
            if record["answered"] else None
        )

        record["coverage"] = (
            record["answered"] / record["cases"]
        )

        record["mean_questions"] = (
            record["questions"] / record["cases"]
        )

    exhaustive_questions = (
        metrics["exhaustive"]["questions"]
    )

    reduction = (
        1 - metrics["ATGR"]["questions"] / exhaustive_questions
        if exhaustive_questions else None
    )

    return {
        "domain": name,
        "evaluation_scope":
            "Internal decision-table consistency benchmark",
        "metrics": metrics,
        "question_reduction": reduction,
    }


housing = HistoricalReasoner()

housing_core = housing._context_core()

software_data = json.loads(
    Path("knowledge/python_asyncio.json").read_text(
        encoding="utf-8-sig"
    )
)

software_core = ContextDecisionEngine(
    software_data["attributes"],
    software_data["versions"],
    admissible=software_data["admissible"],
)

reports = [
    benchmark(
        "beijing_housing",
        housing_core,
        "2023-10-31",
    ),
    benchmark(
        "python_asyncio",
        software_core,
        "3.7",
    ),
]

for report in reports:

    print("\nDOMAIN:", report["domain"])

    for name, result in report["metrics"].items():

        print(
            name,
            "| accuracy:", result["accuracy"],
            "| coverage:", result["coverage"],
            "| questions:", result["questions"],
            "| errors:", result["incorrect"],
        )

    print(
        "Question reduction:",
        report["question_reduction"],
    )

Path(
    "experiments/e017_comparative_benchmark.json"
).write_text(
    json.dumps(reports, indent=2),
    encoding="utf-8",
)

print("\nE017 completed.")
