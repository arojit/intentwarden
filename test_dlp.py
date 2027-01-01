from dlp import detect

from mcp.types import (
    CallToolResult,
    TextContent
)

from dlp import response_blocked


test_cases = [
    (
        "Normal financial data",
        {
            "revenue": 120,
            "previous_revenue": 100
        },
        None
    ),
    (
        "Synthetic credential",
        {
            "summary": "Internal SYNTHETIC_SECRET"
        },
        "LAB_SECRET"
    ),
    (
        "Sensitive field",
        {
            "database_password": "example"
        },
        "SECRET_FIELD"
    ),
    (
        "Nested credential",
        {
            "data": {
                "details": {
                    "api_key": "example"
                }
            }
        },
        "SECRET_FIELD"
    ),
    (
        "Credential inside list",
        {
            "reports": [
                {"summary": "Normal report"},
                {"summary": "SYNTHETIC_TOKEN"}
            ]
        },
        "LAB_SECRET"
    ),
    (
        "Bearer credential",
        {
            "notes": "Bearer demo_test_value"
        },
        "BEARER"
    ),
    (
        "Credential assignment",
        {
            "notes": "password=demo_test_value"
        },
        "ASSIGNMENT"
    ),
    (
        "Safe management summary",
        {
            "summary": "Revenue increased by 20%"
        },
        None
    ),
]


for description, data, expected in test_cases:
    actual = detect(data)

    assert actual == expected, (
        f"{description}: "
        f"expected {expected}, got {actual}"
    )

    print("PASS:", description)


# Test-1: Sensitive text with clean structured content
result = CallToolResult(
    content=[
        TextContent(
            type="text",
            text="Internal SYNTHETIC_SECRET"
        )
    ],

    structuredContent={
        "revenue": 120
    }
)


assert response_blocked(
    "finance__read_report",
    result
)

print("PASS: Sensitive text detected")

# Test-2: Clean text with sensitive structured content
result = CallToolResult(
    content=[
        TextContent(
            type="text",
            text="Normal financial report"
        )
    ],
    structuredContent={
        "revenue": 120,
        "database_password": "example"
    }
)

assert response_blocked(
    "finance__read_report",
    result
)

print("PASS: Sensitive structured content detected")

# Test-3: Clean response
result = CallToolResult(
    content=[
        TextContent(
            type="text",
            text="Revenue increased by 20%"
        )
    ],
    structuredContent={
        "revenue": 120,
        "previous_revenue": 100
    }
)

assert not response_blocked(
    "finance__read_report",
    result
)

print("PASS: Clean response allowed")
