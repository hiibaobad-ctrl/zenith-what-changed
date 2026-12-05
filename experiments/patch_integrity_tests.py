from pathlib import Path

path = Path("tests/test_historical_reasoner.py")

code = path.read_text(encoding="utf-8-sig")

start = code.index(
    "    def test_unmatched_evidence_blocks_candidate(self):"
)

end = code.index(
    'if __name__ == "__main__":',
    start,
)

replacement = '''    def test_unmatched_evidence_blocks_candidate(self):

        modified = deepcopy(self.bindings)

        modified["status"] = "UNVERIFIED"

        with self.assertRaises(ValueError):

            HistoricalReasoner(modified)


'''

code = code[:start] + replacement + code[end:]

path.write_text(code, encoding="utf-8")

print("Regression test updated.")
