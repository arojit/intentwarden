from pydantic import (
    BaseModel,
    ConfigDict,
    Field
)

from mcp.types import (
    CallToolResult,
    TextContent
)


class RevenueResponse(BaseModel):

    model_config = ConfigDict(
        strict=True,
        extra="forbid"
    )

    revenue: int = Field(
        ge=0,
        le=10**12
    )

    previous_revenue: int = Field(
        ge=0,
        le=10**12
    )


def safe_report(
    result: CallToolResult,
    tenant: str
) -> CallToolResult:

    # 1. Reject upstream errors
    if result.isError:

        raise ValueError(
            "UPSTREAM_ERROR"
        )

    # 2. Retrieve structured response
    data = result.structuredContent

    if not isinstance(data, dict):

        raise ValueError(
            "INVALID_RESPONSE_STRUCTURE"
        )

    # 3. Verify response tenant
    if data.get("tenant") != tenant:

        raise ValueError(
            "RESPONSE_TENANT_MISMATCH"
        )

    # 4. Select approved fields
    approved_data = {

        field: data[field]

        for field in RevenueResponse.model_fields

        if field in data
    }

    # 5. Validate business data
    report = RevenueResponse.model_validate(
        approved_data
    )

    # 6. Construct a clean MCP response
    return CallToolResult(

        content=[
            TextContent(
                type="text",
                text=report.model_dump_json()
            )
        ],

        structuredContent=report.model_dump(),

        isError=False
    )