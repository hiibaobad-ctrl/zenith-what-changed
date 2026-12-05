import json
from datetime import date

SOURCES = {
    "zhihu_2021": "https://www.zhihu.com/en/answer/2070300320",
    "beijing_september": (
        "https://www.beijing.gov.cn/zhengce/zcjd/202309/"
        "t20230901_3242582.html"
    ),
    "beijing_november": (
        "https://www.beijing.gov.cn/zhengce/zcjd/202311/"
        "t20231101_3292066.html"
    ),
}

# Illustrative household. These are demo inputs, not the Zhihu author's biography.
HOUSEHOLD = {
    "homes_in_beijing": 0,
    "prior_commercial_mortgages_elsewhere": 1,
    "prior_provident_fund_loans": 0,
}

def assess_september_case(loan_type=None):
    """Evaluate only this household on this historical date."""
    result = {
        "application_date": date(2023, 9, 15).isoformat(),
        "household": HOUSEHOLD.copy(),
        "loan_type": loan_type,
        "original_answer": SOURCES["zhihu_2021"],
    }

    if loan_type is None:
        return {
            **result,
            "status": "needs_clarification",
            "question": "Are you applying for a commercial mortgage or a housing provident fund loan?",
        }

    if loan_type == "commercial":
        return {
            **result,
            "status": "classified",
            "classification": "first-home treatment",
            "reason": (
                "From September 1, this household's prior commercial mortgage "
                "did not prevent first-home treatment because it owned no home in Beijing."
            ),
            "evidence": SOURCES["beijing_september"],
        }

    if loan_type == "provident_fund":
        return {
            **result,
            "status": "classified",
            "classification": "second-home treatment",
            "reason": (
                "On September 15, the provident fund still counted the prior commercial "
                "mortgage. Its separate policy change took effect on November 1."
            ),
            "evidence": SOURCES["beijing_november"],
        }

    raise ValueError(f"Unsupported loan type: {loan_type}")


if __name__ == "__main__":
    cases = [
        assess_september_case(),
        assess_september_case("commercial"),
        assess_september_case("provident_fund"),
    ]
    print(json.dumps(cases, ensure_ascii=False, indent=2))
