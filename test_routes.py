import asyncio
import sys

from pathlib import Path

from mcp import (
    ClientSession,
    StdioServerParameters
)

from mcp.client.stdio import stdio_client

from routes import ROUTES

from security import (
    CURRENT_USER,
    visible_tool_names,
    authorize_and_reserve
)


async def main():

    grant_id = input("Grant ID: ").strip()

    # Collect authorization identifiers
    candidates = {
        route.action
        for route in ROUTES.values()
    }

    # Calculate permitted actions
    permitted = visible_tool_names(
        CURRENT_USER,
        grant_id,
        candidates
    )

    print("\nPermitted actions:", permitted)

    for public_name, route in ROUTES.items():

        if route.tool != "read_report":
            continue

        print("\nPublic tool:", public_name)
        print("Upstream server:", route.script)
        print("Original tool:", route.tool)
        print("Policy action:", route.action)

        params = StdioServerParameters(
            command=sys.executable,
            args=[
                str(
                    Path(__file__).resolve()
                    .with_name(route.script)
                )
            ],
            env={}
        )

        async with stdio_client(params) as streams:

            async with ClientSession(*streams) as client:

                await client.initialize()

                catalog = await client.list_tools()

                names = [
                    tool.name
                    for tool in catalog.tools
                ]

                print("Discovered tools:", names)

                if (
                    catalog.nextCursor is not None
                    or names.count(route.tool) != 1
                ):
                    print("Unavailable or ambiguous tool")
                    continue

                if route.action not in permitted:
                    print("Decision: DENIED")
                    continue

                # Revalidate before execution
                allowed, reason = await asyncio.to_thread(
                    authorize_and_reserve,
                    CURRENT_USER,
                    grant_id,
                    route.action,
                    CURRENT_USER.tenant
                )

                if not allowed:
                    print("Decision: DENIED")
                    continue

                result = await client.call_tool(
                    route.tool,
                    {
                        "tenant": CURRENT_USER.tenant
                    }
                )

                print("Decision: ALLOWED")
                print("Result:", result.content[0].text)


if __name__ == "__main__":
    asyncio.run(main())
