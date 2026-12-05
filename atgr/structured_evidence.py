import hashlib
import json

import requests

from bs4 import BeautifulSoup


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def extract_table(table):

    grid = {}

    for row_index, row in enumerate(
        table.find_all("tr")
    ):

        column_index = 0

        cells = row.find_all(
            ["td", "th"],
            recursive=False,
        )

        for cell in cells:

            while (
                row_index,
                column_index
            ) in grid:

                column_index += 1

            text = cell.get_text(
                " ",
                strip=True,
            )

            rowspan = int(
                cell.get("rowspan", 1)
            )

            colspan = int(
                cell.get("colspan", 1)
            )

            if not (
                1 <= rowspan <= 100
                and 1 <= colspan <= 100
            ):
                raise ValueError(
                    "Unsupported cell span"
                )

            for r in range(
                row_index,
                row_index + rowspan,
            ):

                for c in range(
                    column_index,
                    column_index + colspan,
                ):

                    if (r, c) in grid:
                        raise ValueError(
                            "Overlapping table cells"
                        )

                    grid[(r, c)] = {
                        "text": text,
                        "origin": [
                            row_index,
                            column_index,
                        ],
                        "rowspan": rowspan,
                        "colspan": colspan,
                    }

            column_index += colspan

    if not grid:
        return []

    height = max(
        r for r, c in grid
    ) + 1

    width = max(
        c for r, c in grid
    ) + 1

    return [
        [
            grid.get((r, c))
            for c in range(width)
        ]
        for r in range(height)
    ]


class StructuredEvidenceExtractor:

    def retrieve(self, url):

        response = requests.get(
            url,
            timeout=30,
            headers={
                "User-Agent":
                    "WhatChangedResearch/0.1"
            },
        )

        response.raise_for_status()

        soup = BeautifulSoup(
            response.content,
            "html.parser",
        )

        tables = []

        for index, table in enumerate(
            soup.find_all("table")
        ):

            # Avoid interpreting nested layout tables
            # as independent policy tables.

            if table.find("table"):
                continue

            rows = extract_table(table)

            tables.append({
                "table_index": index,
                "table_sha256": sha256(
                    str(table).encode("utf-8")
                ),
                "table_markup": str(table),
                "rows": rows,
            })

        return {
            "requested_url": url,
            "final_url": response.url,
            "html_sha256": sha256(
                response.content
            ),
            "tables": tables,
        }
