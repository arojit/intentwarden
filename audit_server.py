import logging
import asyncio

from pathlib import Path

from mcp.server.fastmcp import FastMCP


logging.basicConfig(level=logging.INFO)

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

    return AUDIT_REPORTS.get(
        tenant.lower(),
        "Audit report unavailable"
    )


if __name__ == "__main__":
    mcp.run(transport="stdio")
