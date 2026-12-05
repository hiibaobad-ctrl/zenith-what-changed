import json
from pathlib import Path

from atgr.claim_ingestion import ClaimIngestor


engine = ClaimIngestor()

cases = [
    "Does asyncio subprocess work on Windows with the default event loop in Python 3.11?",

    "Python 3.11 默认事件循环支持异步子进程吗？ asyncio",

    "Does asyncio subprocess work on Windows and Linux?",

    "Does asyncio subprocess work in Python 3.7 and 3.11?",

    "北京公积金贷款政策在2023-11-01是否发生变化？",

    "How do I prepare for a university examination?",
]

reports = []

for text in cases:

    result = engine.ingest(text)

    reports.append({
        "input": text,
        "result": result,
    })

    print("\nINPUT:", text)

    print(json.dumps(
        result,
        ensure_ascii=False,
        indent=2,
    ))

Path(
    "experiments/e019_claim_ingestion.json"
).write_text(
    json.dumps(
        reports,
        ensure_ascii=False,
        indent=2,
    ),
    encoding="utf-8",
)

print("\nE019 completed.")
