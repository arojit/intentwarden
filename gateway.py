import asyncio
import logging
import sys
import os

from pathlib import Path

from mcp import (
    ClientSession,
    StdioServerParameters
)

from mcp.client.stdio import stdio_client

from mcp.server import Server
from mcp.server.stdio import stdio_server

from mcp.types import (
    Tool,
    CallToolResult,
    TextContent
)


logging.basicConfig(level=logging.INFO)

gateway = Server("intentwarden")


REVIEWED_NAMES = {
    "read_report",
    "share_report"
}


def reject(reason: str) -> CallToolResult:

    return CallToolResult(
        isError=True,
        content=[
            TextContent(
                type="text",
                text=reason
            )
        ]
    )


async def main():

    grant_id = os.getenv("IW_GRANT_ID")

    if not grant_id:
        raise RuntimeError("Missing grant ID")


    params = StdioServerParameters(
        command=sys.executable,
        args=[
            str(
                Path(__file__).resolve().with_name(
                    "server.py"
                )
            ),
        ],
        env={
            "IW_GRANT_ID": grant_id,
        }
    )

    async with stdio_client(params) as upstream:

        async with ClientSession(*upstream) as client:

            await client.initialize()

            @gateway.list_tools()
            async def list_tools() -> list[Tool]:

                page = await client.list_tools()

                names = [
                    tool.name
                    for tool in page.tools
                ]

                # Reject incomplete or ambiguous catalogs
                if (
                    page.nextCursor is not None
                    or len(names) != len(set(names))
                ):
                    return []

                visible = [
                    tool
                    for tool in page.tools
                    if tool.name in REVIEWED_NAMES
                ]

                logging.info(
                    "IntentWarden discovered %d, exposed %d",
                    len(names),
                    len(visible)
                )

                return visible
            
            @gateway.call_tool(validate_input=False)
            async def forward_call(name, arguments):

                logging.info(
                    "IntentWarden intercepted tool=%s",
                    name if name in REVIEWED_NAMES else "unknown"
                )

                # 1. Validate tool name
                if name not in REVIEWED_NAMES:
                    return reject("TOOL_NOT_ALLOWED")

                # 2. Validate argument structure
                if not isinstance(arguments, dict):
                    return reject("INVALID_ARGUMENTS")

                # 3. Reject missing or additional arguments
                if set(arguments) != {"tenant"}:
                    return reject("INVALID_ARGUMENTS")

                # 4. Validate tenant
                tenant = arguments["tenant"]

                if not isinstance(tenant, str):
                    return reject("INVALID_ARGUMENTS")

                tenant = tenant.strip()

                if not 1 <= len(tenant) <= 64:
                    return reject("INVALID_ARGUMENTS")

                try:

                    # 5. Verify tool availability
                    available_tools = await list_tools()

                    available_names = {
                        tool.name for tool in available_tools
                    }

                    if name not in available_names:
                        return reject("TOOL_UNAVAILABLE")

                    # 6. Forward request
                    result = await client.call_tool(
                        name,
                        {"tenant": tenant}
                    )

                except Exception:

                    logging.error("Upstream MCP request failed")

                    return reject("UPSTREAM_ERROR")

                # 7. Validate expected response format
                if (
                    result.isError
                    or len(result.content) != 1
                    or not isinstance(result.content[0], TextContent)
                ):
                    return reject("UPSTREAM_ERROR")

                # 8. Handle upstream authorization denial
                if result.content[0].text == "ACCESS_DENIED":
                    return reject("ACCESS_DENIED")

                # 9. Return complete MCP response
                return result
            
            async with stdio_server() as downstream:

                await gateway.run(
                    *downstream,
                    gateway.create_initialization_options()
                )


if __name__ == "__main__":
    asyncio.run(main())
