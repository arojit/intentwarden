import os
import time
import sqlite3

from contextlib import closing
from dataclasses import dataclass

from grants import DB_PATH, get_grant
from policies import (
    PERMISSIONS,
    TASK_CONFIG,
    READ_ACTIONS,
    FINANCE_SHARE,
)


@dataclass(frozen=True)
class UserContext:
    user_id: str
    tenant: str
    role: str


CURRENT_USER = UserContext(
    user_id="user_101",
    tenant="acorn",
    role="manager"
)

TASK_PERMISSIONS = {
    "summary": {
        "read_report"
    },
    "share_with_audit": {
        "read_report",
        "share_report"
    }
}


def authorize(
    user: UserContext,
    action: str,
    tenant: str
) -> bool:

    # Step 1: Tenant isolation
    if not user.tenant or tenant.strip().lower() != user.tenant:
        return False

    # Step 2: Retrieve role permissions
    role_permissions = PERMISSIONS.get(user.role, set())

    # Step 3: Retrive task permission
    task = os.getenv("IW_TASK", "")
    task_permission = TASK_PERMISSIONS.get(task, set())

    # Step 4: Calculate effective permissions
    effective_permissions = (role_permissions & task_permission)

    # Step 5: Final authorization decision
    return action in effective_permissions


def _validate_grant(
    user: UserContext,
    grant,
    action: str,
    requested_tenant: str,
    *,
    check_budget: bool = True,
) -> tuple[bool, str]:

    if grant is None:
        return False, "GRANT_NOT_FOUND"

    if grant["user_id"] != user.user_id:
        return False, "USER_MISMATCH"

    if grant["tenant"] != user.tenant:
        return False, "GRANT_TENANT_MISMATCH"

    if requested_tenant.strip().lower() != user.tenant:
        return False, "TENANT_MISMATCH"

    if grant["revoked"]:
        return False, "GRANT_REVOKED"

    if int(time.time()) >= grant["expires_at"]:
        return False, "GRANT_EXPIRED"

    role_permissions = PERMISSIONS.get(
        user.role,
        set()
    )

    if action not in role_permissions:
        return False, "ROLE_DENIED"

    task_config = TASK_CONFIG.get(grant["task"])

    if not task_config:
        return False, "INVALID_TASK"

    if action not in task_config["allowed_tools"]:
        return False, "TASK_DENIED"

    if (
        check_budget
        and action == FINANCE_SHARE
        and grant["shares_left"] <= 0
    ):
        return False, "BUDGET_EXHAUSTED"

    return True, "AUTHORIZED"


def validate_grant(
    user: UserContext,
    grant_id: str,
    action: str,
    requested_tenant: str
) -> tuple[bool, str]:

    try:
        grant = get_grant(grant_id)

        return _validate_grant(
            user,
            grant,
            action,
            requested_tenant
        )

    except sqlite3.Error:
        return False, "GRANT_STORE_UNAVAILABLE"


def authorize_and_reserve(
    user: UserContext,
    grant_id: str,
    action: str,
    requested_tenant: str
) -> tuple[bool, str]:

    try:

        with closing(
            sqlite3.connect(DB_PATH, timeout=5)
        ) as conn, conn:

            conn.row_factory = sqlite3.Row

            # 1. Acquire write transaction
            conn.execute("BEGIN IMMEDIATE")

            # 2. Retrieve latest grant state
            grant = conn.execute("""
                SELECT *
                FROM grants
                WHERE grant_id = ?
            """, (grant_id,)).fetchone()

            # 3. Validate authorization
            allowed, reason = _validate_grant(
                user,
                grant,
                action,
                requested_tenant
            )

            if not allowed:
                return False, reason

            # 4. Read operations consume no share budget
            if action in READ_ACTIONS:
                return True, "AUTHORIZED"

            # 5. Deny unsupported operations
            if action != FINANCE_SHARE:
                return False, "UNSUPPORTED_ACTION"

            # 6. Atomically consume permission
            cursor = conn.execute("""
                UPDATE grants
                SET shares_left = shares_left - 1
                WHERE grant_id = ?
                  AND user_id = ?
                  AND tenant = ?
                  AND shares_left > 0
                  AND revoked = 0
                  AND expires_at > ?
            """, (
                grant_id,
                user.user_id,
                user.tenant,
                int(time.time())
            ))

            # 7. Verify successful reservation
            if cursor.rowcount != 1:
                return False, "RESERVATION_FAILED"

            return True, "PERMISSION_RESERVED"

    except sqlite3.Error:
        return False, "GRANT_STORE_UNAVAILABLE"

def visible_tool_names(
    user: UserContext,
    grant_id: str,
    candidates: set[str]
) -> set[str]:

    try:

        grant = get_grant(grant_id)

    except sqlite3.Error:

        return set()

    if grant is None:
        return set()

    visible = set()

    for tool_name in candidates:

        allowed, reason = _validate_grant(
            user=user,
            grant=grant,
            action=tool_name,
            requested_tenant=user.tenant
        )

        if allowed:
            visible.add(tool_name)

    return visible


def validate_release(
    user: UserContext,
    grant_id: str,
    action: str,
    requested_tenant: str,
):
    try:
        grant = get_grant(grant_id)

        return _validate_grant(
            user,
            grant,
            action,
            requested_tenant,
            check_budget=False,
        )

    except sqlite3.Error:
        return False, "AUTHORIZATION_UNAVAILABLE"
