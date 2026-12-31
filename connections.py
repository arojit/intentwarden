import asyncio
import logging
import sys
import random
import time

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
PING_INTERVAL = 5
PING_TIMEOUT = 3
MAX_BACKOFF = 30
STABLE_SECONDS = 30


async def stopping(
    stop: asyncio.Event,
    seconds: float
) -> bool:

    try:
        async with asyncio.timeout(seconds):
            await stop.wait()

        return True

    except TimeoutError:
        return False


async def serve_session(
    script,
    sessions,
    ready,
    stop,
    on_connect=None,
):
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

    attempt = 0

    while not stop.is_set():

        try:

            logger.info(
                "Connecting to %s",
                script
            )

            async with stdio_client(params) as streams:

                async with ClientSession(
                    *streams
                ) as session:

                    # 1. Initialize MCP session
                    async with asyncio.timeout(
                        STARTUP_SECONDS
                    ):

                        await session.initialize()
                        
                        if on_connect is not None:
                            await on_connect(
                                script,
                                session
                            )

                    if stop.is_set():
                        return

                    # 2. Register healthy connection
                    sessions[script] = session

                    ready.set()

                    started = time.monotonic()

                    logger.info(
                        "Connected to %s",
                        script
                    )

                    try:

                        # 3. Periodic health monitoring
                        while not await stopping(
                            stop,
                            PING_INTERVAL
                        ):

                            async with asyncio.timeout(
                                PING_TIMEOUT
                            ):

                                await session.send_ping()

                            logger.debug(
                                "Health check passed: %s",
                                script
                            )

                            # 4. Reset backoff after stability
                            if (
                                time.monotonic() - started
                                >= STABLE_SECONDS
                            ):
                                attempt = 0

                        return

                    finally:

                        # 5. Remove unhealthy session
                        sessions.pop(script, None)

        except Exception as exc:

            logger.warning(
                "Connection failed: server=%s error=%s",
                script,
                type(exc).__name__
            )

        finally:

            ready.set()

        # 6. Stop if shutdown requested
        if stop.is_set():
            return

        # 7. Exponential backoff
        cap = min(
            MAX_BACKOFF,
            2 ** min(attempt, 10)
        )

        # 8. Add jitter
        delay = random.uniform(
            cap / 2,
            cap
        )

        attempt += 1

        logger.warning(
            "Reconnecting server=%s attempt=%d delay=%.2fs",
            script,
            attempt,
            delay
        )

        # 9. Wait before reconnecting
        await stopping(stop, delay)

@asynccontextmanager
async def open_sessions(on_connect=None):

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
                stop,
                on_connect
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
