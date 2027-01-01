from copy import deepcopy
from atgr.structural_binding import StructuralPolicyBinder
from atgr.historical_reasoner import HistoricalReasoner

original = StructuralPolicyBinder().build()

modified = deepcopy(original)

for row in modified["old_bindings"]:

    if row["category"] == "1":

        row["outcome"] = "FIRST_HOME"

engine = HistoricalReasoner(modified)

result = engine.analyze({
    **engine.REQUIRED_SCOPE,
    "application_date": "2023-10-31",
    "commercial_record_count": 1,
})

print("ATTACK: Modified decision binding")
print("STATUS:", result["status"])
print("CANDIDATE:", result["candidate"])

if result["candidate"] == "FIRST_HOME":

    print("VULNERABILITY CONFIRMED")

else:

    print("MODIFICATION REJECTED")
