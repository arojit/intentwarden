from pseudonyms import PseudonymStore
from pii_engine import PIIEngine


store = PseudonymStore(
    tenant="acorn",
    grant_id="grant_001"
)

engine = PIIEngine(store)

first_response = """
John Smith transferred $500 to Alice Brown.
"""

second_response = """
Alice Brown refunded $200 to John Smith.
"""

sanitized_first = engine.sanitize(
    first_response
)

sanitized_second = engine.sanitize(
    second_response
)

print("First response:")
print(sanitized_first)
print("Second response:")
print(sanitized_second)


john_alias = store.alias(
    "PERSON",
    "John Smith"
)

alice_alias = store.alias(
    "PERSON",
    "Alice Brown"
)


assert john_alias in sanitized_first
assert john_alias in sanitized_second

assert alice_alias in sanitized_first
assert alice_alias in sanitized_second


assert "John Smith" not in sanitized_first
assert "Alice Brown" not in sanitized_first

assert "John Smith" not in sanitized_second
assert "Alice Brown" not in sanitized_second


print("PASS: Consistent pseudonymization")
