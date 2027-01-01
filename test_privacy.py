import json

from mcp.types import (
    CallToolResult,
    TextContent
)

from privacy import PrivacyGuard


guard = PrivacyGuard()


customer_data = {
    "tenant": "acorn",
    "customer_id": "CUST-101",
    "customer_name": "John Doe",
    "email": "john@example.com",
    "phone": "+1-202-555-0142",
    "transaction_amount": 5000,
    "currency": "USD",
    "transaction_status": "SUCCESS"
}


result = CallToolResult(
    content=[
        TextContent(
            type="text",
            text=json.dumps(customer_data)
        )
    ],
    structuredContent=customer_data
)


# Test 1: Financial Analyst
analyst_response = guard.sanitize(

    result=result,

    tenant="acorn",

    role="analyst",

    task="transaction_summary"
)


print("Analyst response:")

print(
    json.dumps(
        analyst_response.structuredContent,
        indent=4
    )
)


# Test 2: Customer Support
support_response = guard.sanitize(
    result=result,
    tenant="acorn",
    role="support",
    task="contact_check"
)


print("Support response:")

print(
    json.dumps(
        support_response.structuredContent,
        indent=4
    )
)


# Test 3: Raw PII removal
for response in [
    analyst_response,
    support_response
]:

    serialized = response.model_dump_json()

    assert "John Doe" not in serialized

    assert "john@example.com" not in serialized

    assert "CUST-101" not in serialized

    assert "+1-202-555-0142" not in serialized


print("PASS: Raw PII removed")


# Test 4: Consistent alias/pseudonymization
first_alias = guard.customer_alias(
    "acorn",
    "CUST-101"
)

second_alias = guard.customer_alias(
    "acorn",
    "CUST-101"
)

assert first_alias == second_alias

print("PASS: Consistent customer alias")


# Test 5: Cross-tenant alias isolation
acorn_alias = guard.customer_alias(
    "acorn",
    "CUST-101"
)

birch_alias = guard.customer_alias(
    "birch",
    "CUST-101"
)

assert acorn_alias != birch_alias

print("PASS: Tenant alias isolation")


# Test 6: Independent session isolation
another_session = PrivacyGuard()

new_alias = another_session.customer_alias(
    "acorn",
    "CUST-101"
)

assert new_alias != acorn_alias

print("PASS: Session alias isolation")


# Test 7: Unauthorized task blocking
try:

    guard.sanitize(
        result=result,
        tenant="acorn",
        role="analyst",
        task="contact_check"
    )

    raise AssertionError(
        "Unauthorized task accepted"
    )

except ValueError:
    print("PASS: Unauthorized task blocked")


# Test 8: Cross-tenant response blocking
try:
    guard.sanitize(
        result=result,
        tenant="birch",
        role="support",
        task="contact_check"
    )

    raise AssertionError(
        "Cross-tenant data accepted"
    )

except ValueError:
    print("PASS: Cross-tenant response blocked")
