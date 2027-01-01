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
    validate_grant,
    authorize_and_reserve,
    visible_tool_names,
    validate_release,
)
from circuit_breaker import CircuitBreaker
from policies import FINANCE_SHARE
from integrity_guard import IntegrityGuard

from response_guard import (
    RevenueResponse,
    safe_report
)
from policies import FINANCE_READ
from dlp import response_blocked


DISCOVERY_TIMEOUT = 3
EXECUTION_TIMEOUT = 10
FAILURE_THRESHOLD = 3
COOLDOWN_SECONDS = 15
DISCOVERY_TIMEOUT = 3
EXECUTION_TIMEOUT = 5


logging.basicConfig(level=logging.INFO)
logging.getLogger("mcp.server.lowlevel.server").setLevel(logging.WARNING)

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


async def verify_server(
    script,
    session,
    integrity_guard
):

    catalog = await catalog_for(session)

    registered = [
        (name, route)
        for name, route in ROUTES.items()
        if route.script == script
    ]

    if registered and not catalog:

        raise RuntimeError(
            f"Unable to verify catalog: {script}"
        )

    for name, route in registered:

        if route.tool not in catalog:

            logging.warning(
                "REGISTERED_TOOL_MISSING tool=%s",
                name
            )

            continue

        verified = await asyncio.to_thread(
            integrity_guard.verified_tool,
            name,
            catalog
        )

        if verified is None:

            logging.warning(
                "TOOL_UNAVAILABLE_OR_QUARANTINED "
                "tool=%s",
                name
            )

            continue

        logging.info(
            "TOOL_INTEGRITY_VERIFIED tool=%s",
            name
        )


async def main():

    grant_id = os.getenv("IW_GRANT_ID")

    if not grant_id:
        raise RuntimeError("Missing grant ID")
    
    # Load and validate trusted baseline
    integrity_guard = IntegrityGuard()

    # Verify integrity of each server's tools
    async def on_connect(script, session):
        await verify_server(
            script,
            session,
            integrity_guard
        )

    # Validate routing configuration
    for name, route in ROUTES.items():
        if name != route.action:
            raise ValueError(
                f"Invalid policy mapping for {name}"
            )
    
    async with open_sessions(
        on_connect=on_connect
    ) as sessions:
        logging.info(
            "Connected to %d upstream servers",
            len(sessions)
        )

        # Initialize circuit breakers for each route
        breakers = {
            name: CircuitBreaker(
                threshold=FAILURE_THRESHOLD,
                cooldown=COOLDOWN_SECONDS
            )
            for name in ROUTES
        }

        @gateway.list_tools()
        async def list_tools() -> list[Tool]:

            permitted = await asyncio.to_thread(
                visible_tool_names,
                CURRENT_USER,
                grant_id,
                set(ROUTES)
            )

            catalogs = {}

            visible = []

            for name, route in ROUTES.items():

                # 1. Check user authorization
                if name not in permitted:
                    continue

                # 2. Retrieve upstream catalog
                if route.script not in catalogs:

                    session = sessions.get(
                        route.script
                    )

                    catalogs[route.script] = (
                        await catalog_for(session)
                    )

                # 3. Verify live tool integrity
                try:
                    verified = await asyncio.to_thread(
                        integrity_guard.verified_tool,
                        name,
                        catalogs[route.script]
                    )

                except Exception:

                    logging.error(
                        "Integrity verification unavailable: %s",
                        name
                    )

                    continue

                if verified is None:
                    continue
                
                # Overwrite the outputSchema for FINANCE_READ tool
                if name == FINANCE_READ:
                    verified = verified.model_copy(
                        update={
                            "outputSchema": (
                                RevenueResponse.model_json_schema()
                            )
                        }
                    )

                # 4. Expose approved definition
                visible.append(verified)

            logging.info(
                "Verified and authorized tools: %s",
                [tool.name for tool in visible]
            )

            return visible
        
        
        async def authorize_release(auth_args, response):
            allowed, reason = await asyncio.to_thread(
                validate_release,
                *auth_args,
            )

            if not allowed:
                return reject(reason)

            return response


        @gateway.call_tool(validate_input=False)
        async def forward_call(name, arguments):

            # 1. Resolve trusted route
            route = ROUTES.get(name)

            if route is None:
                return reject("TOOL_NOT_ALLOWED")
            
            # 1.1 Check integrity guard
            is_blocked = await asyncio.to_thread(
                integrity_guard.is_quarantined,
                name
            )

            if is_blocked:
                return reject("TOOL_QUARANTINED")

            # 2. Validate arguments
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

            # 3. Prepare trusted authorization context
            auth_args = (
                CURRENT_USER,
                grant_id,
                route.action,
                tenant
            )

            # 4. Read-only authorization
            allowed, reason = await asyncio.to_thread(
                validate_grant,
                *auth_args
            )

            if not allowed:

                logging.warning(
                    "Authorization denied: %s",
                    reason
                )

                return reject("ACCESS_DENIED")

            # 5. Check circuit breaker
            breaker = breakers[name]

            ticket = breaker.acquire()

            if ticket is None:

                logging.warning(
                    "CIRCUIT_OPEN tool=%s",
                    name
                )

                return reject("CIRCUIT_OPEN")

            outcome = None

            try:

                # 6. Check upstream availability
                client = sessions.get(route.script)

                if client is None:
                    return reject("SERVER_UNAVAILABLE")

                catalog = await catalog_for(client)

                if route.tool not in catalog:
                    return reject("TOOL_UNAVAILABLE")

                try:
                    verified = await asyncio.to_thread(
                        integrity_guard.verified_tool,
                        name,
                        catalog
                    )

                except Exception:
                    return reject("INTEGRITY_UNAVAILABLE")

                if verified is None:
                    logging.warning(
                        "Execution blocked by integrity guard: %s",
                        name
                    )
                    return reject("TOOL_INTEGRITY_FAILED")

                # 7. Transactional authorization
                allowed, reason = await asyncio.to_thread(
                    authorize_and_reserve,
                    *auth_args
                )

                if not allowed:
                    return reject("ACCESS_DENIED")

                # 8. Prepare execution failure response
                failure = (
                    "EXECUTION_OUTCOME_UNKNOWN"
                    if name == FINANCE_SHARE
                    else "UPSTREAM_ERROR"
                )

                # Assume failure until success is confirmed
                outcome = False

                # 9. Execute upstream tool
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
                        "Execution timeout: %s",
                        name
                    )

                    if name == FINANCE_SHARE:
                        return reject(failure)

                    return reject("UPSTREAM_TIMEOUT")

                except Exception:

                    logging.error(
                        "Upstream execution failed: %s",
                        name
                    )

                    return reject(failure)
                
                # Inspect complete upstream response
                blocked = await asyncio.to_thread(
                    response_blocked,
                    name,
                    result
                )

                if blocked:
                    outcome = None
                    return reject(
                        "RESPONSE_BLOCKED"
                    )

                # 10. Handle tool-level errors
                if result.isError:

                    outcome = None

                    return reject(failure)
                
                # Apply response guard for FINANCE_READ
                if name == FINANCE_READ:
                    try:
                        sanitized = safe_report(
                            result,
                            CURRENT_USER.tenant
                        )

                    except ValueError:
                        logging.warning(
                            "RESPONSE_POLICY_VIOLATION tool=%s",
                            name
                        )

                        outcome = None

                        return reject(
                            "RESPONSE_BLOCKED"
                        )

                    outcome = True

                    return await authorize_release(
                        auth_args,
                        sanitized,
                    )

                # 11. Validate response format
                if (
                    len(result.content) != 1
                    or not isinstance(
                        result.content[0],
                        TextContent
                    )
                ):
                    return reject(failure)

                # 12. Handle business rejection
                if result.content[0].text == "ACCESS_DENIED":

                    outcome = None

                    return reject("ACCESS_DENIED")

                # 13. Confirm successful execution
                outcome = True

                return await authorize_release(
                    auth_args,
                    result,
                )

            finally:

                # 14. Record circuit breaker outcome
                breaker.finish(ticket, outcome)

                logging.info(
                    "CIRCUIT tool=%s state=%s failures=%d",
                    name,
                    breaker.state,
                    breaker.failures
                )
        

        async with stdio_server() as downstream:

            await gateway.run(
                *downstream,
                gateway.create_initialization_options()
            )


if __name__ == "__main__":
    asyncio.run(main())
