import json
from pathlib import Path

from atgr.verification import (
    SourceVerifier,
    normalize,
)


source = SourceVerifier(
    "beijing_evidence.json"
)

old = source.load("official_2018_policy")
new = source.load("official_2023_policy")

def check_ordered_fragments(document, fragments):

    text = normalize(document["text"])
    cursor = 0
    positions = []

    for fragment in fragments:

        target = normalize(fragment)

        position = text.find(target, cursor)

        if position < 0:
            raise ValueError(
                "Missing ordered evidence: "
                + fragment
            )

        positions.append(position)
        cursor = position + len(target)

    return positions


old_anchors = [
    "无住房贷款记录且在本市无住房",
    "首套房贷款政策",
    "仅有1笔住房贷款记录",
    "二套房贷款政策",
    "在本市有2套及以上住房",
    "不予贷款",
    "有2笔及以上住房贷款记录",
]

new_anchors = [
    "一、首套住房认定标准",
    "在北京市无住房",
    "全国范围内无公积金贷款",
    "执行首套住房公积金贷款政策",
]

old_positions = check_ordered_fragments(
    old, old_anchors
)

new_positions = check_ordered_fragments(
    new, new_anchors
)

effective_date = (
    "本通知自2023年11月1日起施行"
)

assert effective_date in normalize(
    new["text"]
)

rows = []

for category, previous in [
    ("0", "FIRST_HOME"),
    ("1", "SECOND_HOME"),
    ("2_PLUS", "NOT_GRANTED"),
]:

    rows.append({
        "beijing_home_count": 0,
        "provident_fund_record_count": 0,
        "commercial_record_category": category,
        "old_outcome": previous,
        "new_outcome": "FIRST_HOME",
    })

output = {
    "domain": "beijing_housing",
    "old_date": "2023-10-31",
    "new_date": "2023-11-01",
    "classification_only": True,
    "scope": {
        "beijing_home_count": 0,
        "provident_fund_record_count": 0,
        "other_eligibility_conditions":
            "assumed_satisfied",
        "transitional_exception":
            "assumed_not_applicable",
        "administrative_scope":
            "standard_beijing_center",
    },
    "source_checks": {
        "old": {
            "source_id": "official_2018_policy",
            "sha256": old["sha256"],
            "anchor_positions": old_positions,
        },
        "new": {
            "source_id": "official_2023_policy",
            "sha256": new["sha256"],
            "anchor_positions": new_positions,
        },
    },
    "review_status":
        "MANUAL_TRANSCRIPTION_REVIEW_PENDING",
    "rows": rows,
}

Path(
    "knowledge/beijing_classification_table.json"
).write_text(
    json.dumps(
        output,
        ensure_ascii=False,
        indent=2,
    ),
    encoding="utf-8",
)

print("Historical decision table created.")
print("Rows:", len(rows))
print("Ordered source anchors matched.")
print("Manual interpretation review remains pending.")
