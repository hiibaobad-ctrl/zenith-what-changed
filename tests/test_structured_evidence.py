import unittest

from bs4 import BeautifulSoup
from atgr.structured_evidence import extract_table


def parse(html):

    soup = BeautifulSoup(
        html,
        "html.parser",
    )

    return extract_table(
        soup.find("table")
    )


class TestStructuredEvidence(unittest.TestCase):

    def test_simple_table(self):

        rows = parse("""
        <table>
          <tr><th>Condition</th><th>Decision</th></tr>
          <tr><td>A</td><td>X</td></tr>
        </table>
        """)

        self.assertEqual(
            rows[1][0]["text"], "A"
        )

        self.assertEqual(
            rows[1][1]["text"], "X"
        )

    def test_rowspan(self):

        rows = parse("""
        <table>
          <tr>
            <td>A</td>
            <td rowspan="2">X</td>
          </tr>
          <tr><td>B</td></tr>
        </table>
        """)

        self.assertEqual(
            rows[0][1]["text"], "X"
        )

        self.assertEqual(
            rows[1][1]["text"], "X"
        )

    def test_colspan(self):

        rows = parse("""
        <table>
          <tr>
            <th colspan="2">Category</th>
          </tr>
          <tr><td>A</td><td>B</td></tr>
        </table>
        """)

        self.assertEqual(
            rows[0][1]["text"],
            "Category",
        )

    def test_origin_preserved(self):

        rows = parse("""
        <table>
          <tr><td rowspan="2">A</td><td>X</td></tr>
          <tr><td>Y</td></tr>
        </table>
        """)

        self.assertEqual(
            rows[1][0]["origin"],
            [0, 0],
        )

    def test_empty_table(self):

        self.assertEqual(
            parse("<table></table>"),
            [],
        )

    def test_invalid_span(self):

        with self.assertRaises(ValueError):

            parse("""
            <table>
              <tr>
                <td rowspan="0">A</td>
              </tr>
            </table>
            """)

    def test_missing_cell_preserved(self):

        rows = parse("""
        <table>
          <tr><td>A</td><td>X</td></tr>
          <tr><td>B</td></tr>
        </table>
        """)

        self.assertIsNone(rows[1][1])

    def test_combined_spans(self):

        rows = parse("""
        <table>
          <tr>
            <td rowspan="2" colspan="2">A</td>
            <td>X</td>
          </tr>
          <tr><td>Y</td></tr>
        </table>
        """)

        self.assertEqual(
            rows[1][1]["text"], "A"
        )

        self.assertEqual(
            rows[1][2]["text"], "Y"
        )


if __name__ == "__main__":
    unittest.main()
