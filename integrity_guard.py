import logging
import sqlite3

import quarantine

from mcp.types import Tool

from integrity import manifest_entry
from manifest import load, APPROVED

from routes import ROUTES


logger = logging.getLogger(
    "intentwarden.integrity"
)


class IntegrityGuard:

    def __init__(self):

        self.approved = load(APPROVED)

        quarantine.initialize()

        logger.info(
            "Loaded %d approved tool definitions",
            len(self.approved)
        )


    def is_quarantined(self, name: str) -> bool:

        try:
            return quarantine.blocked(name)

        except sqlite3.Error:
            logger.error(
                "QUARANTINE_STORE_UNAVAILABLE tool=%s",
                name
            )

            return True

    
    def quarantine(
        self,
        name: str,
        reason: str,
        expected=None,
        observed=None
    ):

        try:
            created = quarantine.record(
                name,
                reason,
                expected,
                observed
            )

            if created:
                logger.warning(
                    "TOOL_QUARANTINED "
                    "tool=%s reason=%s "
                    "expected=%s observed=%s",
                    name,
                    reason,
                    expected,
                    observed
                )

        except sqlite3.Error:
            logger.critical(
                "QUARANTINE_WRITE_FAILED tool=%s",
                name
            )

            raise

    
    def verified_tool(
        self,
        name: str,
        catalog: dict
    ) -> Tool | None:

        # 1. Reject previously quarantined tools
        if self.is_quarantined(name):
            return None

        # 2. Resolve trusted route
        route = ROUTES.get(name)

        if route is None:
            return None

        # 3. Retrieve approved baseline
        expected = self.approved.get(name)

        if expected is None:
            self.quarantine(
                name,
                "NO_APPROVED_BASELINE"
            )

            return None

        # 4. Retrieve live upstream definition
        live_tool = catalog.get(route.tool)

        if live_tool is None:
            return None

        try:
            # 5. Calculate current fingerprint
            observed = manifest_entry(
                name,
                route,
                live_tool
            )

        except (ValueError, TypeError):
            self.quarantine(
                name,
                "INVALID_TOOL_DEFINITION"
            )

            return None

        # 6. Compare complete manifest entries
        if observed != expected:
            self.quarantine(
                name=name,
                reason="FINGERPRINT_MISMATCH",
                expected=expected["sha256"],
                observed=observed["sha256"]
            )

            return None

        # 7. Reconstruct the approved definition
        approved_tool = Tool.model_validate(
            expected["payload"]["definition"]
        )

        # 8. Apply public namespace
        return approved_tool.model_copy(
            update={"name": name}
        )

