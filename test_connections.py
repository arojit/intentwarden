import asyncio

from connections import open_sessions
from routes import ROUTES


async def main():

    async with open_sessions() as sessions:

        print("\nTotal registered routes:", len(ROUTES))

        print("Total active sessions:", len(sessions))

        print("\nConnected servers:")

        for script, session in sessions.items():

            print("\nServer:", script)

            print("Session ID:", id(session))

            response = await session.list_tools()

            for tool in response.tools:

                print("Tool:", tool.name)

        print("\nChecking route mappings:")

        for public_name, route in ROUTES.items():

            session = sessions[route.script]

            print(
                public_name,
                "->",
                route.script,
                "->",
                id(session)
            )

    print("\nAll connections closed")

    finance_read = sessions[
        ROUTES["finance__read_report"].script
    ]

    finance_share = sessions[
        ROUTES["finance__share_report"].script
    ]

    audit_read = sessions[
        ROUTES["audit__read_report"].script
    ]


    assert finance_read is finance_share

    assert finance_read is not audit_read

    assert len(sessions) == 2


    print("Connection reuse test passed")


if __name__ == "__main__":
    asyncio.run(main())
