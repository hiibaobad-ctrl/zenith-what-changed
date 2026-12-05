import json
from pathlib import Path

from atgr.source_manifest import SourceManifestVerifier

from atgr.verification import (
    SourceVerifier,
    normalize,
    fingerprint,
)


class StructuralPolicyBinder:

    def __init__(self):

        self.source = SourceVerifier(
            "beijing_evidence.json"
        )

    def bind_old_table(self, report):

        headers = [
            "序号",
            "借款申请人住房及贷款情况",
            "适用政策",
        ]

        candidates = []

        for table in report["tables"]:

            if not table["rows"]:
                continue

            first = table["rows"][0]

            values = [
                normalize(cell["text"])
                if cell else ""
                for cell in first
            ]

            if values == [
                normalize(h) for h in headers
            ]:
                candidates.append(table)

        if len(candidates) != 1:
            raise ValueError(
                "Policy table cannot be uniquely identified"
            )

        table = candidates[0]

        definitions = [
            (
                "0",
                "无住房贷款记录且在本市无住房",
                "首套房贷款政策",
                "FIRST_HOME",
            ),
            (
                "1",
                "仅有1笔住房贷款记录",
                "二套房贷款政策",
                "SECOND_HOME",
            ),
            (
                "2_PLUS",
                "有2笔及以上住房贷款记录",
                "不予贷款",
                "NOT_GRANTED",
            ),
        ]

        bindings = []

        for category, condition, decision, outcome in definitions:

            matches = []

            for index, row in enumerate(table["rows"]):

                if len(row) != 3 or not all(row):
                    continue

                if normalize(row[1]["text"]) != normalize(condition):
                    continue

                if normalize(row[2]["text"]) != normalize(decision):
                    raise ValueError(
                        "Condition-decision mismatch"
                    )

                matches.append({
                    "category": category,
                    "outcome": outcome,
                    "source_id": "official_2018_policy",
                    "source_url": report["final_url"],
                    "html_sha256": report["html_sha256"],
                    "table_sha256": table["table_sha256"],
                    "table_index": table["table_index"],
                    "row_index": index,
                    "condition_cell": row[1],
                    "decision_cell": row[2],
                })

            if len(matches) != 1:
                raise ValueError(
                    "Missing or ambiguous condition"
                )

            bindings.extend(matches)

        return bindings

    def build(self):

        report = json.loads(
            Path(
                "experiments/e008_structured_evidence.json"
            ).read_text(encoding="utf-8-sig")
        )

        old_document = self.source.load(
            "official_2018_policy"
        )

        new_document = self.source.load(
            "official_2023_policy"
        )

        if report["requested_url"] != old_document["requested_url"]:
            raise ValueError("Source URL mismatch")

        verifier = SourceManifestVerifier()

        verifier.validate_table(report)

        for document in (old_document, new_document):

            expected = verifier.manifest["documents"][
                document["source_id"]
            ]["text_sha256"]

            observed = fingerprint(document["text"])

            if observed != expected:
                raise ValueError(
                    "Consumed source fingerprint mismatch"
                )

        bindings = self.bind_old_table(report)

        for binding in bindings:

            for key in (
                "condition_cell",
                "decision_cell",
            ):

                check = self.source.verify_quote(
                    "official_2018_policy",
                    binding[key]["text"],
                )

                if check["status"] != "QUOTE_MATCHED":
                    raise ValueError(
                        "Structured evidence fidelity failure"
                    )

        anchors = [
            "在北京市无住房",
            "全国范围内无公积金贷款",
            "执行首套住房公积金贷款政策",
            "本通知自2023年11月1日起施行",
        ]

        text = normalize(new_document["text"])

        cursor = 0
        positions = []

        for anchor in anchors:

            target = normalize(anchor)

            position = text.find(target, cursor)

            if position < 0:
                raise ValueError(
                    "Updated policy evidence missing"
                )

            positions.append(position)
            cursor = position + len(target)

        return {
            "status": "STRUCTURAL_BINDINGS_MATCHED",
            "old_bindings": bindings,
            "old_text_sha256": old_document["sha256"],
            "new_evidence": {
                "source_id": "official_2023_policy",
                "source_url": new_document["final_url"],
                "source_hash": new_document["sha256"],
                "anchors": anchors,
                "positions": positions,
            },
            "review_status":
                "MANUAL_INTERPRETATION_REVIEW_PENDING",
        }


if __name__ == "__main__":

    result = StructuralPolicyBinder().build()

    Path(
        "experiments/e009_structural_bindings.json"
    ).write_text(
        json.dumps(
            result,
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    print("STATUS:", result["status"])

    for binding in result["old_bindings"]:

        print(
            binding["category"],
            "->",
            binding["outcome"],
            "| table:",
            binding["table_index"],
            "| row:",
            binding["row_index"],
        )

    print("REVIEW:", result["review_status"])
