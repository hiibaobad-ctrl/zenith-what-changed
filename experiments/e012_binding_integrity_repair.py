from copy import deepcopy

from atgr.structural_binding import StructuralPolicyBinder
from atgr.historical_reasoner import HistoricalReasoner
from atgr.binding_integrity import BindingIntegrityError


original = StructuralPolicyBinder().build()

modified = deepcopy(original)

for row in modified["old_bindings"]:

    if row["category"] == "1":

        row["outcome"] = "FIRST_HOME"

print("TEST 1: Modified incoming binding")

try:

    HistoricalReasoner(modified)

except BindingIntegrityError as exc:

    print("PASS: Modification rejected")
    print("REASON:", str(exc))

else:

    raise AssertionError(
        "Modified binding was accepted"
    )


print("\nTEST 2: Valid original binding")

engine = HistoricalReasoner(original)

facts = {
    **engine.REQUIRED_SCOPE,
    "application_date": "2023-10-31",
    "commercial_record_count": 1,
}

result = engine.analyze(facts)

assert result["candidate"] == "SECOND_HOME"

print("PASS:", result["candidate"])


print("\nTEST 3: Runtime decision modification")

for row in engine.old_rows:

    if row["commercial_record_category"] == "1":

        row["outcome"] = "FIRST_HOME"

try:

    engine.analyze(facts)

except BindingIntegrityError as exc:

    print("PASS: Runtime modification detected")
    print("REASON:", str(exc))

else:

    raise AssertionError(
        "Runtime modification was accepted"
    )


print("\nE012 completed successfully.")
