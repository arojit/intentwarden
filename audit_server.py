import logging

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


@mcp.tool()
def read_report(tenant: str) -> str:
    """
    Read the internal security audit
    and compliance report of a company.
    """

    logger.info(
        "AUDIT_SERVER tool=read_report"
    )

    return AUDIT_REPORTS.get(
        tenant.lower(),
        "Audit report unavailable"
    )


if __name__ == "__main__":
    mcp.run(transport="stdio")
