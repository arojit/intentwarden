import asyncio
import sqlite3

from contextlib import closing

import quarantine

from integrity import manifest_entry
from manifest import load, APPROVED
from routes import ROUTES
from connections import open_sessions


def initialize():

    quarantine.initialize()

    with closing(
        sqlite3.connect(quarantine.DB)
    ) as db, db:

        db.execute("""
            CREATE TABLE IF NOT EXISTS resolutions (

                incident_id INTEGER PRIMARY KEY
                    REFERENCES incidents(id),

                reviewer TEXT NOT NULL,

                justification TEXT NOT NULL,

                verified_sha256 TEXT NOT NULL

            )
        """)


def list_incidents():

    with closing(
        sqlite3.connect(quarantine.DB)
    ) as db:

        db.row_factory = sqlite3.Row

        rows = db.execute("""
            SELECT
                id,
                tool,
                reason,
                detected_at,
                resolved_at,

                CASE
                    WHEN resolved_at IS NULL
                    THEN 'OPEN'
                    ELSE 'RESOLVED'
                END AS status

            FROM incidents

            ORDER BY detected_at DESC, id DESC
        """).fetchall()

        return [
            dict(row)
            for row in rows
        ]


def inspect_incident(number: int):

    with closing(
        sqlite3.connect(quarantine.DB)
    ) as db:

        db.row_factory = sqlite3.Row

        row = db.execute("""
            SELECT

                i.*,

                r.reviewer,

                r.justification,

                r.verified_sha256

            FROM incidents i

            LEFT JOIN resolutions r

                ON i.id = r.incident_id

            WHERE i.id = ?

        """, (number,)).fetchone()

        if row is None:

            raise ValueError(
                "Unknown incident"
            )

        return dict(row)


def commit_resolution(
    number: int,
    name: str,
    reviewer: str,
    reason: str,
    digest: str
):

    with closing(
        sqlite3.connect(quarantine.DB)
    ) as db, db:

        db.execute("PRAGMA foreign_keys = ON")

        db.execute("BEGIN IMMEDIATE")

        result = db.execute("""
            UPDATE incidents

            SET resolved_at = unixepoch()

            WHERE id = ?

            AND tool = ?

            AND resolved_at IS NULL

        """, (number, name))

        if result.rowcount != 1:

            raise ValueError(
                "Incident no longer open"
            )

        db.execute("""
            INSERT INTO resolutions (
                incident_id,
                reviewer,
                justification,
                verified_sha256
            )

            VALUES (?, ?, ?, ?)

        """, (
            number,
            reviewer,
            reason,
            digest
        ))


async def resolve(
    number: int,
    reviewer: str,
    reason: str,
    digest: str
):

    # 1. Validate administrative input
    if not reviewer.strip() or not reason.strip():

        raise ValueError(
            "Reviewer and justification required"
        )

    # 2. Retrieve incident
    incident = inspect_incident(number)

    if incident["resolved_at"] is not None:

        raise ValueError(
            "Incident already resolved"
        )

    # 3. Resolve trusted route
    name = incident["tool"]

    route = ROUTES[name]

    # 4. Retrieve approved baseline
    approved = load(APPROVED)[name]

    # 5. Verify reviewed fingerprint
    if digest != approved["sha256"]:

        raise ValueError(
            "Review the current baseline again"
        )

    # 6. Establish fresh upstream connection
    async with open_sessions() as sessions:

        session = sessions.get(route.script)

        if session is None:

            raise ValueError(
                "Upstream server unavailable"
            )

        async with asyncio.timeout(5):

            page = await session.list_tools()

    # 7. Validate upstream catalog
    tools = {
        tool.name: tool
        for tool in page.tools
    }

    if (
        page.nextCursor is not None
        or len(tools) != len(page.tools)
        or route.tool not in tools
    ):

        raise ValueError(
            "Incomplete or ambiguous catalog"
        )

    # 8. Generate current manifest entry
    observed = manifest_entry(
        name,
        route,
        tools[route.tool]
    )

    # 9. Compare live and approved definitions
    if observed != approved:

        raise ValueError(
            "Live definition differs from approval"
        )

    # 10. Recheck approved baseline
    if load(APPROVED)[name] != approved:

        raise ValueError(
            "Approval changed during review"
        )

    # 11. Commit resolution
    commit_resolution(
        number,
        name,
        reviewer,
        reason,
        digest
    )
