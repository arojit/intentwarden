from pseudonyms import PseudonymStore


store = PseudonymStore(
    tenant="acorn",
    grant_id="grant_001"
)

# Test 1: Consistent identity
john_1 = store.alias(
    "PERSON",
    "John Smith"
)

john_2 = store.alias(
    "PERSON",
    "John Smith"
)

assert john_1 == john_2

print("PASS: Consistent identity")


# Test 2: Different identities
alice = store.alias(
    "PERSON",
    "Alice Brown"
)

assert john_1 != alice

print("PASS: Different identities")


# Test 3: Case normalization
john_3 = store.alias(
    "PERSON",
    "JOHN SMITH"
)

assert john_1 == john_3

print("PASS: Case normalization")


# Test 4: Different tenant
birch_store = PseudonymStore(
    tenant="birch",
    grant_id="grant_001"
)

birch_john = birch_store.alias(
    "PERSON",
    "John Smith"
)

assert birch_john != john_1

print("PASS: Tenant isolation")


# Test 5: Different grant
new_store = PseudonymStore(
    tenant="acorn",
    grant_id="grant_002"
)

new_john = new_store.alias(
    "PERSON",
    "John Smith"
)

assert new_john != john_1

print("PASS: Grant isolation")


# Test 6: No raw names in the alias dictionary
assert "John Smith" not in str(store.aliases)

print("PASS: No raw identity in mapping")


# Test 7: Session cleanup
store.close()

assert len(store.aliases) == 0

try:
    store.alias("PERSON", "John Smith")

    raise AssertionError(
        "Closed session accepted"
    )

except RuntimeError:

    print("PASS: Closed session rejected")
