import argparse
import json
from pathlib import Path
from urllib.parse import urlsplit

EVIDENCE_FILE = Path(__file__).with_name("beijing_evidence.json")


def main():
    data = json.loads(EVIDENCE_FILE.read_text(encoding="utf-8-sig"))
    parser = argparse.ArgumentParser(description="Evaluate the historical Beijing demo household.")
    parser.add_argument(
        "--date",
        default="2023-09-15",
        choices=sorted({row["application_date"] for row in data["results"]}),
    )
    parser.add_argument("--loan", choices=["commercial", "provident_fund"])
    args = parser.parse_args()

    candidates = [
        row for row in data["results"] if row["application_date"] == args.date
    ]

    if args.loan is None:
        result = {
            "status": "needs_clarification",
            "question": "Are you applying for a commercial mortgage or a housing provident fund loan?",
        }
    else:
        row = next((row for row in candidates if row["loan_type"] == args.loan), None)
        if row is None:
            result = {
                "status": "insufficient_evidence",
                "reason": "The curated demo has no verified result for this date and loan type.",
            }
        else:
            evidence = []
            for excerpt in row["evidence"]:
                source = data["sources"][excerpt["source_id"]]
                if urlsplit(source["url"]).scheme != "https":
                    parser.error(f'Invalid evidence URL for {excerpt["source_id"]}')
                evidence.append({**excerpt, **source})
            result = {
                "status": "classified",
                "classification": row["classification"],
                "evidence": evidence,
            }

    print(json.dumps({
        "application_date": args.date,
        "loan_type": args.loan,
        **result,
    }, indent=2))


if __name__ == "__main__":
    main()
