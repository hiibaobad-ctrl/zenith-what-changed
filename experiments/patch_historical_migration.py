from pathlib import Path

path = Path("atgr/historical_reasoner.py")

code = path.read_text(encoding="utf-8-sig")

if "from atgr.context_engine import ContextDecisionEngine" in code:
    raise SystemExit("Migration already installed")

code = (
    "from atgr.context_engine import ContextDecisionEngine\n\n"
    + code
)

marker = "    def compare(self):"

helper = """    def _context_core(self):

        return ContextDecisionEngine(
            attributes={
                "commercial_record_category": [
                    "0", "1", "2_PLUS"
                ]
            },
            versions={
                self.DATES[0]: self.old_rows,
                self.DATES[1]: self.new_rows,
            },
        )

"""

if marker not in code:
    raise ValueError("Comparison method not found")

code = code.replace(
    marker,
    helper + marker,
    1,
)

old = """        return self.reducts.compare(
            self.old_rows,
            self.new_rows,
            ["commercial_record_category"],
        )"""

new = """        return self._context_core().compare_versions(
            self.DATES[0],
            self.DATES[1],
        )"""

if old not in code:
    raise ValueError("Original comparison not found")

code = code.replace(old, new, 1)

start = code.index("        rows = (", code.index("    def analyze("))

end = code.index(
    '        if refinement["status"]',
    start,
)

replacement = """        generic_result = self._context_core().analyze(
            day,
            {
                "commercial_record_category": category,
            },
        )

        granule = generic_result["compatible_contexts"]
        refinement = generic_result["refinement"]

"""

code = code[:start] + replacement + code[end:]

compile(code, str(path), "exec")

path.write_text(code, encoding="utf-8")

print("Historical reasoner migrated to generic context engine.")
