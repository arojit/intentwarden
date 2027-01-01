from mcp.types import (
    CallToolResult,
    TextContent
)

from response_guard import safe_report


original_data = {
    "tenant": "acorn",
    "revenue": 120,
    "previous_revenue": 100,
    "database_password": "SYNTHETIC_SECRET",
    "customer_email": "customer@example.com",
    "internal_notes": "Confidential information"
}


result = CallToolResult(

    content=[
        TextContent(
            type="text",
            text=str(original_data)
        )
    ],

    structuredContent=original_data,

    isError=False
)


sanitized = safe_report(
    result,
    "acorn"
)


print("Sanitized response:")

print(
    sanitized.model_dump_json(
        indent=4
    )
)


# Testing if sensitive data exists in the response
serialized = sanitized.model_dump_json()

assert "SYNTHETIC_SECRET" not in serialized

assert "customer@example.com" not in serialized

assert "internal_notes" not in serialized

assert "database_password" not in serialized

print("PASS: Sensitive fields removed")


# Testing if the cross tenant response is blocked
wrong_tenant = result.model_copy(

    update={
        "structuredContent": {
            **original_data,
            "tenant": "birch"
        }
    }
)


try:

    safe_report(
        wrong_tenant,
        "acorn"
    )

    raise AssertionError(
        "Cross-tenant response was accepted"
    )

except ValueError:
    print("PASS: Cross-tenant response blocked")


# Testing if the wrong data type is blocked
invalid_type = result.model_copy(

    update={
        "structuredContent": {
            **original_data,
            "revenue": "120"
        }
    }
)


try:

    safe_report(
        invalid_type,
        "acorn"
    )

    raise AssertionError(
        "Invalid revenue type accepted"
    )

except ValueError:
    print("PASS: Invalid data type blocked")


# Testing if the unknown field is removed
unexpected_field = result.model_copy(
    update={
        "structuredContent": {
            **original_data,
            "internal_api_token": "SYNTHETIC_TOKEN"
        }
    }
)

clean = safe_report(
    unexpected_field,
    "acorn"
)

assert "SYNTHETIC_TOKEN" not in clean.model_dump_json()
print("PASS: Unknown field removed")


# Testing if the missing field is blocked
missing_field = result.model_copy(
    update={
        "structuredContent": {
            "tenant": "acorn",
            "revenue": 120
        }
    }
)


try:
    safe_report(
        missing_field,
        "acorn"
    )

    raise AssertionError(
        "Incomplete response accepted"
    )
except ValueError:
    print("PASS: Missing required field blocked")

