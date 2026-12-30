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

            # calling export report
            result = await client.call_tool(
                "export_report",
                {
                    "tenant": "Acorn"
                }
            )

            print(result.content[0].text)


if __name__ == "__main__":
    asyncio.run(main())
