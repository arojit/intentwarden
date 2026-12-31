import asyncio
import logging
import sys

from pathlib import Path
from contextlib import asynccontextmanager

from mcp import (
    ClientSession,
    StdioServerParameters
)

from mcp.client.stdio import stdio_client

from routes import ROUTES

logger = logging.getLogger("intentwarden.connections")


STARTUP_SECONDS = 5


async def serve_session(
    script,
    sessions,
    ready,
    stop
):

    try:

        logger.info("Connecting to %s", script)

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

        async with stdio_client(params) as streams:

            async with ClientSession(*streams) as session:

                # Initialize with timeout
                async with asyncio.timeout(
                    STARTUP_SECONDS
                ):

                    await session.initialize()

                # Register successful connection
                sessions[script] = session

                logger.info(
                    "Connected to %s",
                    script
                )

                # Notify connection manager
                ready.set()

                # Keep session alive
                await stop.wait()

    except Exception:

        logger.exception(
            "MCP connection failed: %s",
            script
        )

    finally:

        # Remove unavailable session
        sessions.pop(script, None)

        # Signal startup completion even on failure
        ready.set()

        logger.info(
            "Session closed: %s",
            script
        )


@asynccontextmanager
async def open_sessions():

    sessions = {}

    # Shared shutdown event
    stop = asyncio.Event()

    # Unique upstream servers
    scripts = {
        route.script
        for route in ROUTES.values()
    }

    # Individual readiness events
    ready = {
        script: asyncio.Event()
        for script in scripts
    }

    # Start independent connection tasks
    tasks = [

        asyncio.create_task(
            serve_session(
                script,
                sessions,
                ready[script],
                stop
            )
        )

        for script in scripts
    ]

    try:

        # Wait for startup attempts
        try:

            async with asyncio.timeout(
                STARTUP_SECONDS
            ):

                await asyncio.gather(
                    *(
                        event.wait()
                        for event in ready.values()
                    )
                )

        except TimeoutError:

            logger.warning(
                "Gateway startup deadline reached"
            )

        logger.info(
            "Available MCP servers: %s",
            list(sessions.keys())
        )

        # Allow gateway to use available sessions
        yield sessions

    finally:

        logger.info("Shutting down MCP sessions")

        stop.set()

        await asyncio.gather(
            *tasks,
            return_exceptions=True
        )
