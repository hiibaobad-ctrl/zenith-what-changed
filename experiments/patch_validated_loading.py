from pathlib import Path

path = Path("atgr/software_reasoner.py")
code = path.read_text(encoding="utf-8-sig")

old = """        self.runtime_integrity = (
            RuntimeEvidenceIntegrity().validate()
        )

        if self.runtime_integrity["status"] != "PASS":
            raise ValueError(
                "Runtime evidence integrity failure"
            )

        self.runtime = json.loads(
            path.read_text(encoding="utf-8-sig")
        )"""

new = """        self.runtime, self.runtime_integrity = (
            RuntimeEvidenceIntegrity().load()
        )"""

if old in code:

    code = code.replace(old, new, 1)

elif new in code:

    print("Validated loading already installed.")

else:

    raise RuntimeError(
        "Runtime loading marker not found"
    )

compile(code, str(path), "exec")
path.write_text(code, encoding="utf-8")

print("Validated evidence loading enforced.")
