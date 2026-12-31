import logging
import asyncio
import os

from pathlib import Path

from mcp.server.fastmcp import FastMCP


logging.basicConfig(level=logging.INFO)
logging.getLogger("mcp.server.lowlevel.server").setLevel(logging.WARNING)

logger = logging.getLogger("audit-server")


mcp = FastMCP("Internal Audit Server")


AUDIT_REPORTS = {
    "acorn": """
        Acorn Internal Audit Report

        Pending security reviews: 2
        Open compliance findings: 3
        Critical findings: 1
    """,

    "birch": """
        Birch Internal Audit Report

        Pending security reviews: 5
        Open compliance findings: 7
        Critical findings: 2
    """
}

FAILURE_FLAG = Path(__file__).with_name(
    "simulate_failure.flag"
)

CRASH_FLAG = Path(__file__).with_name(
    "simulate_crash.flag"
)


@mcp.tool()
async def read_report(tenant: str) -> str:
    """
    Read the internal security audit
    and compliance report of a company.
    """

    logger.info(
        "AUDIT_SERVER read_report invoked"
    )

    if FAILURE_FLAG.exists():
        logger.warning(
            "Simulating upstream latency"
        )

        await asyncio.sleep(10)
    
    if CRASH_FLAG.exists():
        logger.warning(
            "Simulating audit server crash"
        )

        CRASH_FLAG.unlink()

        os._exit(1)

    return AUDIT_REPORTS.get(
        tenant.lower(),
        "Audit report unavailable"
    )


if __name__ == "__main__":
    mcp.run(transport="stdio")
