"""Deterministic guardrail tests (plain Python mirror of contract logic)."""

HAZARD_WORDS = ("battery", "chemical", "paint", "medical", "e-waste", "used oil")
MEAT_WORDS = ("meat", "fish", "chicken bone", "seafood")
CONTAMINATED_WORDS = ("contaminated", "mouldy", "moldy", "rotten")

def contains(text, words):
    return any(w in text.lower() for w in words)

def guard(route, hazard, description):
    if hazard or contains(description, HAZARD_WORDS):
        return "HAZARDOUS"
    if contains(description, CONTAMINATED_WORDS) and route in ("REUSE", "RECYCLE"):
        return "REJECT"
    if contains(description, MEAT_WORDS) and route in ("REUSE", "RECYCLE"):
        return "COMPOST"
    if route not in ("HAZARDOUS", "COMPOST", "RECYCLE", "REUSE", "REJECT"):
        return "REJECT"
    return route

# Hazard can never be loosened, whatever the judge said.
assert guard("REUSE", False, "old battery pack") == "HAZARDOUS"
assert guard("COMPOST", True, "garden leaves") == "HAZARDOUS"
assert guard("RECYCLE", False, "tin of paint") == "HAZARDOUS"
# Contaminated items cannot be swapped or recycled.
assert guard("REUSE", False, "mouldy cardboard") == "REJECT"
assert guard("RECYCLE", False, "contaminated plastic") == "REJECT"
# Meat/fish organics compost, never reuse.
assert guard("REUSE", False, "leftover fish bones") == "COMPOST"
assert guard("COMPOST", False, "meat scraps") == "COMPOST"
# Clean items keep their judged route.
assert guard("REUSE", False, "intact wooden chair") == "REUSE"
assert guard("RECYCLE", False, "clean glass jars") == "RECYCLE"
assert guard("COMPOST", False, "banana peels") == "COMPOST"
# Unknown routes fail safe.
assert guard("FEED", False, "bread") == "REJECT"

print("all guardrail tests passed")
