import asyncio
import logging
import os

from mcp.server import Server
from mcp.server.stdio import stdio_server

from mcp.types import (
    Tool,
    CallToolResult,
    TextContent
)

from connections import open_sessions
from routes import ROUTES

from security import (
    CURRENT_USER,
    authorize_and_reserve,
    visible_tool_names,
)

DISCOVERY_TIMEOUT = 3
EXECUTION_TIMEOUT = 10


logging.basicConfig(level=logging.INFO)

gateway = Server("intentwarden")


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

async def catalog_for(session):

    if session is None:
        return {}

    try:
        async with asyncio.timeout(
            DISCOVERY_TIMEOUT
        ):

            page = await session.list_tools()

        tools = {
            tool.name: tool
            for tool in page.tools
        }

        if page.nextCursor is not None:
            return {}

        if len(tools) != len(page.tools):
            return {}

        return tools

    except TimeoutError:
        logging.warning(
            "Upstream tool discovery timed out"
        )
        return {}

    except Exception:
        logging.exception(
            "Upstream tool discovery failed"
        )
        return {}


async def main():

    grant_id = os.getenv("IW_GRANT_ID")

    if not grant_id:
        raise RuntimeError("Missing grant ID")

    # Validate routing configuration
    for name, route in ROUTES.items():
        if name != route.action:
            raise ValueError(
                f"Invalid policy mapping for {name}"
            )
    
    async with open_sessions() as sessions:
        logging.info(
            "Connected to %d upstream servers",
            len(sessions)
        )

        @gateway.list_tools()
        async def list_tools() -> list[Tool]:

            # Step 1: Evaluate permitted actions
            permitted = await asyncio.to_thread(
                visible_tool_names,
                CURRENT_USER,
                grant_id,
                set(ROUTES)
            )

            # Step 2: Request-local catalog cache
            catalogs = {}

            visible = []

            # Step 3: Iterate over trusted routes
            for name, route in ROUTES.items():

                if name not in permitted:
                    continue

                # Step 4: Discover each server once
                if route.script not in catalogs:

                    session = sessions.get(route.script)

                    catalogs[route.script] = (
                        await catalog_for(session)
                    )

                # Step 5: Find original tool
                tool = catalogs[route.script].get(
                    route.tool
                )

                if tool is None:
                    continue

                # Step 6: Expose namespaced tool
                public_tool = tool.model_copy(
                    update={
                        "name": name
                    }
                )

                visible.append(public_tool)

            logging.info(
                "Visible tools: %s",
                [tool.name for tool in visible]
            )

            return visible
        
        @gateway.call_tool(validate_input=False)
        async def forward_call(name, arguments):

            # 1. Resolve trusted route
            route = ROUTES.get(name)

            if route is None:
                return reject("TOOL_NOT_ALLOWED")

            # 2. Validate argument structure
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

            try:

                # 3. Resolve upstream connection
                client = sessions.get(route.script)
                if client is None:
                    logging.warning(
                        "Upstream server unavailable: %s",
                        route.script
                    )
                    return reject("SERVER_UNAVAILABLE")

                # 4. Check upstream availability
                catalog = await catalog_for(client)

                if route.tool not in catalog:
                    return reject("TOOL_UNAVAILABLE")

                # 5. Authorize namespaced action
                allowed, reason = await asyncio.to_thread(
                    authorize_and_reserve,
                    CURRENT_USER,
                    grant_id,
                    route.action,
                    tenant
                )

                logging.info(
                    "user=%s tool=%s server=%s "
                    "allowed=%s reason=%s",
                    CURRENT_USER.user_id,
                    name,
                    route.script,
                    allowed,
                    reason
                )

                if not allowed:
                    return reject("ACCESS_DENIED")

                # 6. Execute original upstream tool
                try:
                    async with asyncio.timeout(
                        EXECUTION_TIMEOUT
                    ):
                        result = await client.call_tool(
                            route.tool,
                            {
                                "tenant": CURRENT_USER.tenant
                            }
                        )

                except TimeoutError:
                    logging.warning(
                        "Tool execution timeout: %s",
                        name
                    )

                    if name == "finance__share_report":
                        return reject(
                            "EXECUTION_OUTCOME_UNKNOWN"
                        )

                    return reject("UPSTREAM_TIMEOUT")

            except Exception:

                logging.error(
                    "Gateway operation failed for %s",
                    name
                )

                return reject("GATEWAY_ERROR")

            # 7. Validate response
            if (
                result.isError
                or len(result.content) != 1
                or not isinstance(
                    result.content[0],
                    TextContent
                )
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
