import json
from pathlib import Path

path = Path("knowledge/beijing_housing.json")

data = json.loads(
    path.read_text(encoding="utf-8-sig")
)

hypotheses = {
    "R001": (
        "在北京市无成套住房的家庭，"
        "申请商业性个人住房贷款时，"
        "不论是否有以往住房贷款记录，"
        "可按首套住房信贷政策执行。"
    ),
    "R002": (
        "2023年11月1日之前，在北京无房、"
        "有商业贷款记录、无公积金贷款记录的"
        "缴存职工家庭申请公积金贷款时，"
        "按二套住房政策认定。"
    ),
    "R003": (
        "自11月1日起，在北京市无房、"
        "有商业贷款记录、无公积金贷款记录的"
        "公积金缴存职工家庭，"
        "可执行首套住房公积金贷款政策。"
    ),
}

for rule in data["rules"]:

    rule_id = rule["rule_id"]

    rule["hypothesis"] = hypotheses[rule_id]

    assert "?" not in rule["hypothesis"]
    assert "\ufffd" not in rule["hypothesis"]

    print(rule_id, "REPAIRED")
    print(rule["hypothesis"])

path.write_text(
    json.dumps(
        data,
        ensure_ascii=False,
        indent=2,
    ),
    encoding="utf-8",
)

print("Knowledge base repaired successfully.")
