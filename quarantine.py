import sqlite3

from pathlib import Path
from contextlib import closing


DB = Path(__file__).resolve().with_name(
    "quarantine.db"
)


def initialize():

    with closing(sqlite3.connect(DB)) as db, db:

        db.execute("""
            CREATE TABLE IF NOT EXISTS incidents (

                id INTEGER PRIMARY KEY,

                tool TEXT NOT NULL,

                reason TEXT NOT NULL,

                expected TEXT,

                observed TEXT,

                detected_at INTEGER NOT NULL
                    DEFAULT (unixepoch()),

                resolved_at INTEGER

            )
        """)

        db.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS
                one_active_incident

            ON incidents(tool)

            WHERE resolved_at IS NULL
        """)


def record(
    name: str,
    reason: str,
    expected=None,
    observed=None
) -> bool:

    with closing(
        sqlite3.connect(DB, timeout=2)
    ) as db, db:

        result = db.execute("""
            INSERT INTO incidents (
                tool,
                reason,
                expected,
                observed
            )

            VALUES (?, ?, ?, ?)

            ON CONFLICT(tool)
            WHERE resolved_at IS NULL

            DO NOTHING
        """, (
            name,
            reason,
            expected,
            observed
        ))

        return result.rowcount == 1


def blocked(name: str) -> bool:

    with closing(
        sqlite3.connect(DB, timeout=2)
    ) as db:

        result = db.execute("""
            SELECT 1

            FROM incidents

            WHERE tool = ?

            AND resolved_at IS NULL
        """, (name,))

        return result.fetchone() is not None
