from pathlib import Path

path = Path("atgr/context_engine.py")
code = path.read_text(encoding="utf-8-sig")

old = "def __init__(self, attributes, versions):"

new = """def __init__(self, attributes, versions, admissible=None):

        self.admissible = deepcopy(admissible)"""

if old not in code:
    raise ValueError("Constructor not found")

code = code.replace(old, new, 1)

old = """        expected = set(
            product(*self.attributes.values())
        )"""

new = """        full_universe = set(
            product(*self.attributes.values())
        )

        if self.admissible is None:
            expected = full_universe
        else:
            expected = set()

            for context in self.admissible:

                if set(context) != set(self.attributes):
                    raise ValueError(
                        "Incomplete admissible context"
                    )

                for field, value in context.items():

                    if not self.valid_value(field, value):
                        raise ValueError(
                            "Invalid admissible category"
                        )

                key = self.context_key(context)

                if key in expected:
                    raise ValueError(
                        "Duplicate admissible context"
                    )

                expected.add(key)

            if not expected:
                raise ValueError(
                    "Empty admissible universe"
                )

            if not expected.issubset(full_universe):
                raise ValueError(
                    "Invalid admissible universe"
                )"""

if old not in code:
    raise ValueError("Universe validation not found")

code = code.replace(old, new, 1)

path.write_text(code, encoding="utf-8")

print("Constrained universe support installed.")
