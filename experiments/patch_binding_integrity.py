from pathlib import Path

path = Path("atgr/historical_reasoner.py")

code = path.read_text(encoding="utf-8-sig")

if "from atgr.binding_integrity import" in code:
    raise SystemExit("Patch already installed")

imports = """from atgr.binding_integrity import (
    validate_binding,
    canonical_digest,
    verify_snapshot,
)

"""

old = """        self.bindings = (
            bindings if bindings is not None
            else StructuralPolicyBinder().build()
        )"""

new = """        reference = StructuralPolicyBinder().build()

        proposed = (
            reference if bindings is None
            else bindings
        )

        validation = validate_binding(
            proposed,
            reference,
        )

        self.bindings = validation["snapshot"]

        self.binding_digest = validation["sha256"]"""

if old not in code:
    raise ValueError("Original constructor not found")

code = imports + code.replace(old, new, 1)

marker = "    def compare(self):"

replacement = """        self._snapshot_digest = canonical_digest(
            self._reasoning_snapshot()
        )

    def _reasoning_snapshot(self):

        return {
            "bindings": self.bindings,
            "old_rows": self.old_rows,
            "new_rows": self.new_rows,
        }

    def _assert_integrity(self):

        verify_snapshot(
            self._reasoning_snapshot(),
            self._snapshot_digest,
        )

    def compare(self):

        self._assert_integrity()"""

if marker not in code:
    raise ValueError("Comparison method not found")

code = code.replace(
    marker,
    replacement,
    1,
)

marker = "    def analyze(self, facts):"

replacement = """    def analyze(self, facts):

        self._assert_integrity()"""

if marker not in code:
    raise ValueError("Analyze method not found")

code = code.replace(
    marker,
    replacement,
    1,
)

path.write_text(code, encoding="utf-8")

print("Binding integrity protection installed.")
