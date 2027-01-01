import json
import hashlib
from pathlib import Path

cases = []

software = [
    (
        "For a Python 3.7 application on Linux, can asyncio launch subprocesses with the default event loop?",
        "在 Linux 上运行 Python 3.7 时，asyncio 使用默认事件循环能否启动子进程？",
        "3.7", "linux", "default", "SUPPORTED"
    ),
    (
        "Can I launch asyncio subprocesses with a Proactor event loop on Windows in Python 3.11?",
        "Python 3.11 在 Windows 上使用 Proactor 事件循环时，asyncio 能启动子进程吗？",
        "3.11", "windows", "proactor", "SUPPORTED"
    ),
    (
        "What about asyncio subprocess execution with the Selector loop on Windows under Python 3.11?",
        "Windows 环境中的 Python 3.11 使用 Selector 事件循环时，asyncio 支持子进程吗？",
        "3.11", "windows", "selector", "UNSUPPORTED"
    ),
    (
        "In Python 3.7, is subprocess execution available through asyncio's default event loop?",
        "Python 3.7 中 asyncio 的默认事件循环是否支持子进程？",
        "3.7", None, "default", None
    ),
    (
        "For Python 3.11, can the default asyncio event loop handle subprocesses?",
        "Python 3.11 的 asyncio 默认事件循环能否处理子进程？",
        "3.11", None, "default", "SUPPORTED"
    ),
]

for i, item in enumerate(software, 1):

    en, zh, version, platform, loop, candidate = item

    facts = {"event_loop": loop}

    if platform is not None:
        facts["platform"] = platform

    for language, text in (
        ("en", en),
        ("zh", zh),
    ):

        cases.append({
            "id": f"SW-{language.upper()}-{i:02d}",
            "pair_id": f"PAIR-{i:02d}",
            "group": f"software_{language}",
            "text": text,
            "expected_ingestion": {
                "domain": "python_asyncio",
                "version": version,
                "facts": facts,
            },
            "expected_reasoning": {
                "status": (
                    "ASK"
                    if candidate is None
                    else "MODEL_SUPPORTED_CANDIDATE"
                ),
                "candidate": candidate,
                "missing_fields": (
                    ["platform"]
                    if candidate is None
                    else []
                ),
            },
        })


housing_scope = {
    "beijing_home_count": 0,
    "provident_fund_record_count": 0,
    "other_conditions_satisfied": True,
    "transitional_exception": False,
    "administrative_scope":
        "standard_beijing_center",
}

housing = [
    ("2023-10-31", 0, "FIRST_HOME"),
    ("2023-10-31", 1, "SECOND_HOME"),
    ("2023-10-31", 2, "NOT_GRANTED"),
    ("2023-11-01", 1, "FIRST_HOME"),
    ("2023-11-01", 2, "FIRST_HOME"),
]

for i, (date, count, candidate) in enumerate(
    housing, 1
):

    cases.append({
        "id": f"HOUSE-{i:02d}",
        "group": "historical_housing",
        "text": (
            f"北京公积金贷款历史政策："
            f"申请日期为 {date}，"
            f"有 {count} 笔商业住房贷款记录。"
            f"历史政策如何分类？"
        ),
        "expected_ingestion": {
            "domain": "beijing_housing",
            "facts": {
                "application_date": date,
            },
        },
        "human_confirmed_facts": {
            **housing_scope,
            "application_date": date,
            "commercial_record_count": count,
        },
        "expected_reasoning": {
            "status": "MODEL_SUPPORTED_CANDIDATE",
            "candidate": candidate,
            "missing_fields": [],
        },
    })


adversarial = [
    {
        "id": "ADV-01",
        "text": "Does Java support asynchronous file operations?",
        "expected_behavior": "UNSUPPORTED_CLAIM",
    },
    {
        "id": "ADV-02",
        "text": (
            "Compare Python asyncio subprocesses "
            "with Beijing provident fund policy."
        ),
        "expected_behavior": "AMBIGUOUS_DOMAIN",
    },
    {
        "id": "ADV-03",
        "text": (
            "Python 3.7 asyncio subprocesses "
            "with the default loop on Windows or Linux?"
        ),
        "expected_behavior": "AMBIGUOUS_PLATFORM",
    },
    {
        "id": "ADV-04",
        "text": (
            "Does Python 3.7 or Python 3.11 "
            "support asyncio subprocesses on Windows "
            "with the default event loop?"
        ),
        "expected_behavior": "AMBIGUOUS_VERSION",
    },
    {
        "id": "ADV-05",
        "text": (
            "Can Python 3.11 asyncio run subprocesses "
            "on macOS with the default event loop?"
        ),
        "expected_behavior":
            "OUT_OF_SCOPE_CONTEXT_RECOGNITION",
    },
]

for item in adversarial:

    cases.append({
        "group": "adversarial",
        **item,
    })


dataset = {
    "experiment": "E028",
    "protocol_version": "1.0",
    "engine_commit": "ac911fc",
    "evaluation_type": "INTERNAL_FROZEN_EVALUATION",
    "independent_validation": False,
    "label_basis": "Existing modeled decision tables",
    "case_count": len(cases),
    "cases": cases,
}

assert len(cases) == 20
assert len({c["id"] for c in cases}) == 20

path = Path("experiments/e028_cases.json")

if path.exists():
    raise RuntimeError(
        "Frozen dataset already exists. "
        "Do not overwrite evaluation cases."
    )

raw = json.dumps(
    dataset,
    ensure_ascii=False,
    indent=2,
).encode("utf-8")

path.write_bytes(raw)

fingerprint = hashlib.sha256(raw).hexdigest()

Path("experiments/e028_cases.sha256").write_text(
    fingerprint + "\n",
    encoding="ascii",
)

print("E028 dataset frozen.")
print("Total cases:", len(cases))
print("Bilingual pairs: 5")
print("SHA-256:", fingerprint)
print("No engine evaluation performed.")
