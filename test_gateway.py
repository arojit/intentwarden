import asyncio
import sys

from mcp import (
    ClientSession,
    StdioServerParameters
)

from mcp.client.stdio import stdio_client


async def main():

    params = StdioServerParameters(
        command=sys.executable,
        args=["gateway.py"]
    )

    async with stdio_client(params) as streams:

        async with ClientSession(*streams) as client:

            await client.initialize()

            print("\nConnected to IntentWarden")

            response = await client.list_tools()

            print("\nAvailable tools:")

            for tool in response.tools:
                print("Tool:", tool.name)

            result = await client.call_tool(
                "read_report",
                {
                    "tenant": "Acorn"
                }
            )

            print("\nTool result:")
            print(result.content[0].text)

            print("Is error:", result.isError)


if __name__ == "__main__":
    asyncio.run(main())
