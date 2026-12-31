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

from security import (
    CURRENT_USER,
    authorize_and_reserve,
    visible_tool_names,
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
        env={}
    )

    async with stdio_client(params) as upstream:

        async with ClientSession(*upstream) as client:

            await client.initialize()

            async def reviewed_catalog() -> list[Tool]:

                page = await client.list_tools()

                names = [
                    tool.name
                    for tool in page.tools
                ]

                # Reject incomplete catalogs
                if page.nextCursor is not None:
                    return []

                # Reject duplicate tool names
                if len(names) != len(set(names)):
                    return []

                reviewed = [
                    tool
                    for tool in page.tools
                    if tool.name in REVIEWED_NAMES
                ]

                logging.info(
                    "Upstream tools=%d reviewed=%d",
                    len(names),
                    len(reviewed)
                )

                return reviewed
            
            @gateway.list_tools()
            async def list_tools() -> list[Tool]:

                try:

                    # 1. Discover reviewed tools
                    catalog = await reviewed_catalog()

                    # 2. Extract tool names
                    candidates = {
                        tool.name
                        for tool in catalog
                    }

                    # 3. Evaluate permissions without consumption
                    permitted_names = await asyncio.to_thread(
                        visible_tool_names,
                        CURRENT_USER,
                        grant_id,
                        candidates
                    )

                    # 4. Filter tool definitions
                    visible_tools = [
                        tool
                        for tool in catalog
                        if tool.name in permitted_names
                    ]

                    # 5. Record discovery decision
                    logging.info(
                        "user=%s role=%s visible_tools=%s",
                        CURRENT_USER.user_id,
                        CURRENT_USER.role,
                        sorted(permitted_names)
                    )

                    return visible_tools

                except Exception:

                    logging.error("Tool discovery failed")

                    return []
            
            @gateway.call_tool(validate_input=False)
            async def forward_call(name, arguments):

                # 1. Tool allowlisting
                if name not in REVIEWED_NAMES:
                    return reject("TOOL_NOT_ALLOWED")

                # 2. Argument validation
                if not isinstance(arguments, dict):
                    return reject("INVALID_ARGUMENTS")

                if set(arguments) != {"tenant"}:
                    return reject("INVALID_ARGUMENTS")

                tenant = arguments["tenant"]

                if not isinstance(tenant, str):
                    return reject("INVALID_ARGUMENTS")

                tenant = tenant.strip()

                if not 1 <= len(tenant) <= 64:
                    return reject("INVALID_ARGUMENTS")

                # 3. Check upstream tool availability
                try:

                    available_tools = await reviewed_catalog()

                    available_names = {
                        tool.name for tool in available_tools
                    }

                    if name not in available_names:
                        return reject("TOOL_UNAVAILABLE")

                except Exception:

                    logging.error("Tool discovery failed")

                    return reject("UPSTREAM_ERROR")

                # 4. Centralized authorization
                try:

                    allowed, reason = await asyncio.to_thread(
                        authorize_and_reserve,
                        CURRENT_USER,
                        grant_id,
                        name,
                        tenant
                    )

                except Exception:

                    logging.error("Authorization engine failure")

                    return reject("ACCESS_DENIED")

                # 5. Security decision logging
                logging.info(
                    "user=%s tool=%s allowed=%s reason=%s",
                    CURRENT_USER.user_id,
                    name,
                    allowed,
                    reason
                )

                # 6. Block unauthorized requests
                if not allowed:
                    return reject("ACCESS_DENIED")

                # 7. Forward authorized request
                try:

                    result = await client.call_tool(
                        name,
                        {
                            "tenant": CURRENT_USER.tenant
                        }
                    )

                except Exception:

                    logging.error("Upstream MCP request failed")

                    return reject("UPSTREAM_ERROR")

                # 8. Validate response format
                if (
                    result.isError
                    or len(result.content) != 1
                    or not isinstance(result.content[0], TextContent)
                ):
                    return reject("UPSTREAM_ERROR")

                if result.content[0].text == "ACCESS_DENIED":
                    return reject("ACCESS_DENIED")

                return result
            
            async with stdio_server() as downstream:

                await gateway.run(
                    *downstream,
                    gateway.create_initialization_options()
                )


if __name__ == "__main__":
    asyncio.run(main())
