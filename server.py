import logging

from mcp.server.fastmcp import FastMCP

from security import (
    CURRENT_USER,
    authorize_report_access
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("mcp-financial-server")

mcp = FastMCP("Financial Document Server")

REPORTS = {
    "acorn": "Acorn Q1 revenue was 120 units.",
    "birch": "Birch Q1 revenue was 90 units."
}


@mcp.tool()
def read_report(tenant: str) -> str:
    """
    Read the quarterly financial report of a company.
    Provide the company name as the tenant.
    """

    authorized = authorize_report_access(CURRENT_USER, tenant)

    if not authorized:
        logger.warning(
            f"Unauthorized access attempt by "
            f"{CURRENT_USER.user_id} to report {tenant}"
        )
        raise PermissionError(
            f"User {CURRENT_USER.user_id} is not authorized to access "
            f"report {tenant}"
        )
    
    logger.info(
        f"User {CURRENT_USER.user_id} "
        f"successfully accessed report {tenant}"
    )

    return REPORTS.get(CURRENT_USER.tenant, "Report unavailable")



if __name__ == "__main__":
    mcp.run(transport="stdio")
