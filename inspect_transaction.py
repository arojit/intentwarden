import asyncio
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from privacy import PrivacyGuard
from pseudonyms import PseudonymStore


async def main():

    params = StdioServerParameters(
        command=sys.executable,
        args=["server.py"],
    )

    async with stdio_client(params) as streams:
        async with ClientSession(*streams) as session:
            await session.initialize()

            result = await session.call_tool(
                "read_transaction",
                {"tenant": "acorn"},
            )

            print("\nTEXT CONTENT")
            print(result.content)
            
            store = PseudonymStore(
                tenant="acorn",
                grant_id="local-test-grant",
            )

            guard = PrivacyGuard(store)

            try:
                analyst_result = guard.sanitize(
                    result=result,
                    tenant="acorn",
                    role="analyst",
                    task="transaction_summary",
                )

                print("\nANALYST RESPONSE")
                print(analyst_result.structuredContent)

                support_result = guard.sanitize(
                    result=result,
                    tenant="acorn",
                    role="support",
                    task="contact_check",
                )

                print("\nSUPPORT RESPONSE")
                print(support_result.structuredContent)

                for response in (
                    analyst_result,
                    support_result,
                ):
                    serialized = response.model_dump_json()

                    for sensitive_value in (
                        "CUST-123456",
                        "John Smith",
                        "john@example.com",
                        "+12025550123",
                        "Customer requested a callback.",
                    ):
                        assert sensitive_value not in serialized

                print("\nPRIVACY CHECKS PASSED")

            finally:
                store.close()


if __name__ == "__main__":
    asyncio.run(main())
