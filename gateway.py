import asyncio
import logging
import sys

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


async def main():

    params = StdioServerParameters(
        command=sys.executable,
        args=[
            str(
                Path(__file__).resolve().with_name(
                    "server.py"
                )
            )
        ]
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
            async def block_call(name, arguments):

                return CallToolResult(
                    isError=True,
                    content=[
                        TextContent(
                            type="text",
                            text="DISCOVERY_ONLY"
                        )
                    ]
                )
            
            async with stdio_server() as downstream:

                await gateway.run(
                    *downstream,
                    gateway.create_initialization_options()
                )


if __name__ == "__main__":
    asyncio.run(main())
