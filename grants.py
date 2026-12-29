import sqlite3
import time
import uuid

from pathlib import Path
from contextlib import closing


DB_PATH = Path(__file__).resolve().parent / "grants.db"

TASK_CONFIG = {
    "summary": {
        "shares_left": 0,
        "ttl": 300
    },
    "share_with_audit": {
        "shares_left": 1,
        "ttl": 300
    }
}


def initialize_db():

    with closing(sqlite3.connect(DB_PATH)) as conn, conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS grants (
                grant_id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                tenant TEXT NOT NULL,
                task TEXT NOT NULL,
                shares_left INTEGER NOT NULL
                    CHECK(shares_left >= 0),
                created_at INTEGER NOT NULL,
                expires_at INTEGER NOT NULL,
                revoked INTEGER NOT NULL DEFAULT 0
                    CHECK(revoked IN (0, 1))
            )
        """)

def issue_grant(
    user_id: str,
    tenant: str,
    task: str
) -> str:

    # 1. Validate the requested task
    if task not in TASK_CONFIG:
        raise ValueError("Invalid task")

    # 2. Retrieve trusted configuration
    config = TASK_CONFIG[task]

    # 3. Generate a unique grant ID
    grant_id = uuid.uuid4().hex

    # 4. Calculate timestamps
    created_at = int(time.time())
    expires_at = created_at + config["ttl"]

    # 5. Retrieve execution budget
    shares_left = config["shares_left"]

    # 6. Store grant in database
    with closing(sqlite3.connect(DB_PATH)) as conn, conn:

        conn.execute("""
            INSERT INTO grants (
                grant_id,
                user_id,
                tenant,
                task,
                shares_left,
                created_at,
                expires_at,
                revoked
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            grant_id,
            user_id,
            tenant,
            task,
            shares_left,
            created_at,
            expires_at,
            0
        ))

    return grant_id


if __name__ == "__main__":
    initialize_db()
    
    grant_id = issue_grant(
        user_id="user_101",
        tenant="acorn",
        task="share_with_audit"
    )

    print("Grant created successfully")
    print("Grant ID:", grant_id)
