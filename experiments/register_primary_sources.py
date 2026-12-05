import json
from pathlib import Path

sources = {
    "official_2018_policy": {
        "title": "Beijing provident fund policy notice 2018",
        "url": "https://gjj.beijing.gov.cn/web/zwgk61/2024zcwj/436433464/436433467/436438951/index.html"
    },
    "official_2023_policy": {
        "title": "Beijing provident fund policy notice 2023",
        "url": "https://www.beijing.gov.cn/zhengce/zhengcefagui/202310/t20231031_3291301.html"
    },
    "official_2018_gazette": {
        "title": "Beijing government gazette 2018 policy",
        "url": "https://www.beijing.gov.cn/zhengce/zhengcefagui/201905/t20190522_61487.html"
    }
}

for filename in [
    "beijing_evidence.json",
    "knowledge/beijing_housing.json",
]:

    path = Path(filename)

    data = json.loads(
        path.read_text(encoding="utf-8-sig")
    )

    data["sources"].update(sources)

    path.write_text(
        json.dumps(
            data,
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    print("Updated:", filename)

print("Primary policy sources registered.")
