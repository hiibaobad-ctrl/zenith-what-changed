from pathlib import Path

path = Path("atgr/decision_granules.py")
code = path.read_text(encoding="utf-8-sig")

old = """        if not scores or max(scores.values()) <= 1e-12:"""

new = """        interaction_fallback = False

        if (
            scores
            and max(scores.values()) <= 1e-12
            and len(inspection["known_outcomes"]) > 1
        ):

            splittable = {
                field: len(self.partition(scenarios, [field]))
                for field in candidate_fields
                if len(self.partition(scenarios, [field])) > 1
            }

            if splittable:

                selected = max(
                    sorted(splittable),
                    key=splittable.get,
                )

                groups = self.partition(
                    scenarios, [selected]
                )

                return {
                    "status": "REFINEMENT_REQUIRED",
                    "inspection": inspection,
                    "information_gain": scores,
                    "refinement_field": selected,
                    "selection_method": "ATTRIBUTE_INTERACTION_FALLBACK",
                    "granules": [
                        {
                            "value": key[0],
                            **self.inspect(group),
                        }
                        for key, group in groups.items()
                    ],
                }

        if not scores or max(scores.values()) <= 1e-12:"""

if old not in code:
    raise ValueError("Refinement marker not found")

if "ATTRIBUTE_INTERACTION_FALLBACK" in code:
    raise ValueError("Patch already installed")

path.write_text(
    code.replace(old, new, 1),
    encoding="utf-8",
)

print("Attribute interaction fallback installed.")
