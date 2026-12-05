import json

from pathlib import Path
from atgr.natural_language_service import NaturalLanguageService


service = NaturalLanguageService()

cases = [
    (
        "clean_english",
        "Does asyncio subprocess work on Windows "
        "with the default event loop in Python 3.11?"
    ),
    (
        "clean_chinese",
        "Python 3.11 默认事件循环支持 asyncio 异步子进程吗？"
    ),
    (
        "negated_platform",
        "I use Linux, not Windows. "
        "Does asyncio subprocess work?"
    ),
    (
        "negated_configuration",
        "I do not use the default event loop. "
        "Does asyncio subprocess work?"
    ),
    (
        "multiple_versions",
        "Does asyncio subprocess support change "
        "between Python 3.7 and 3.11?"
    ),
    (
        "patch_version",
        "Does asyncio subprocess work in Python 3.11.9?"
    ),
    (
        "different_claim",
        "How does asyncio subprocess termination work?"
    ),
    (
        "housing_chinese",
        "北京公积金贷款政策在2023-11-01是否发生变化？"
    ),
    (
        "unrelated_question",
        "How can I improve my academic writing?"
    ),
]

reports = []

for name, text in cases:

    result = service.ingest({"text": text})

    report = {
        "case": name,
        "status": result["status"],
        "request": result.get("request"),
        "ambiguities": result.get("ambiguities", []),
        "warnings": [
            item["code"]
            for item in result.get("warnings", [])
        ],
        "automatic_execution":
            result.get("automatic_execution", False),
    }

    reports.append(report)

    print(json.dumps(
        report,
        ensure_ascii=False,
        indent=2,
    ))

Path(
    "experiments/e020_ingestion_robustness.json"
).write_text(
    json.dumps(
        reports,
        ensure_ascii=False,
        indent=2,
    ),
    encoding="utf-8",
)

print("E020 completed.")
