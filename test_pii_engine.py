from pii_engine import PIIEngine


engine = PIIEngine()

text = """
John Smith is a registered customer
with customer ID CUST-104829.

His email is john@example.com.

He requested a refund of $500
after a failed transaction in Amsterdam.
"""

sanitized = engine.sanitize(text)

print("\nSanitized output:")
print(sanitized)

assert "john@example.com" not in sanitized

assert "CUST-104829" not in sanitized

assert "$500" in sanitized

if "John Smith" in sanitized:
    print("WARNING: Person name was missed")

if "Amsterdam" in sanitized:
    print("WARNING: Location was missed")

print("Mandatory checks passed")
