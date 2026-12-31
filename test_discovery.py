import asyncio
import sys

from mcp import (
    ClientSession,
    StdioServerParameters
)

from mcp.client.stdio import stdio_client


async def main():

    grant_id = input("Grant ID: ").strip()

    params = StdioServerParameters(
        command=sys.executable,
        args=["gateway.py"],
        env={
            "IW_GRANT_ID": grant_id
        }
    )

    async with stdio_client(params) as streams:

        async with ClientSession(*streams) as client:

            await client.initialize()

            async def discover():

                response = await client.list_tools()

                names = [
                    tool.name
                    for tool in response.tools
                ]

                print("Available tools:", names)

            print("\n--- Initial discovery ---")

            await discover()

            print("\n--- Second discovery ---")

            await discover()

            print("\n--- Attempt sharing ---")

            result = await client.call_tool(
                "share_report",
                {"tenant": "Acorn"}
            )

            print("Result:", result.content[0].text)

            print("\n--- Discovery after sharing ---")

            await discover()

            print("\n--- Attempt sharing again ---")

            result = await client.call_tool(
                "share_report",
                {"tenant": "Acorn"}
            )

            print("Result:", result.content[0].text)


if __name__ == "__main__":
    asyncio.run(main())