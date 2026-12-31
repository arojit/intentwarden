import sys

from pathlib import Path

from contextlib import (
    AsyncExitStack,
    asynccontextmanager
)

from mcp import (
    ClientSession,
    StdioServerParameters
)

from mcp.client.stdio import stdio_client

from routes import ROUTES


@asynccontextmanager
async def open_sessions():

    sessions = {}

    async with AsyncExitStack() as stack:

        for route in ROUTES.values():

            script = route.script

            # Reuse an existing connection
            if script in sessions:
                continue

            # Configure upstream MCP server
            params = StdioServerParameters(
                command=sys.executable,
                args=[
                    str(
                        Path(__file__)
                        .resolve()
                        .with_name(script)
                    )
                ],
                env={}
            )

            # Start upstream subprocess
            streams = await stack.enter_async_context(
                stdio_client(params)
            )

            # Create MCP session
            session = await stack.enter_async_context(
                ClientSession(*streams)
            )

            # Initialize MCP protocol
            await session.initialize()

            # Register session
            sessions[script] = session

        yield sessions
