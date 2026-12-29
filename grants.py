import sqlite3
import time
import uuid

from pathlib import Path
from contextlib import closing

from policies import PERMISSIONS, TASK_CONFIG


DB_PATH = Path(__file__).resolve().parent / "grants.db"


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
    role: str,
    task: str,
) -> str:

    # 1. Validate the requested task
    if task not in TASK_CONFIG:
        raise ValueError("Invalid task")

    # 2. Retrieve trusted configuration
    config = TASK_CONFIG[task]

    # 3. Check role-based permissions
    role_permissions = PERMISSIONS.get(
        role,
        set()
    )

    requested_permissions = config["allowed_tools"]

    if not requested_permissions.issubset(role_permissions):
        raise ValueError("Role does not have permissions for this task")

    # 4. Generate a unique grant ID
    grant_id = uuid.uuid4().hex

    # 5. Calculate timestamps
    created_at = int(time.time())
    expires_at = created_at + config["ttl"]

    # 6. Retrieve execution budget
    shares_left = config["shares_left"]

    # 7. Store grant in database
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

def get_grant(grant_id: str):

    with closing(sqlite3.connect(DB_PATH)) as conn:

        conn.row_factory = sqlite3.Row

        result = conn.execute("""
            SELECT *
            FROM grants
            WHERE grant_id = ?
        """, (grant_id,))

        grant = result.fetchone()

        return dict(grant) if grant else None

def revoke_grant(grant_id: str) -> bool:

    with closing(
        sqlite3.connect(DB_PATH, timeout=5)
    ) as conn, conn:

        cursor = conn.execute("""
            UPDATE grants
            SET revoked = 1
            WHERE grant_id = ?
              AND revoked = 0
        """, (grant_id,))

        return cursor.rowcount == 1


if __name__ == "__main__":
    initialize_db()

    grant_id = issue_grant(
        user_id="user_101",
        tenant="acorn",
        task="share_with_audit",
        role="manager",
    )

    print("Grant created successfully")
    print("Grant ID:", grant_id)
