import os
import time
import sqlite3

from dataclasses import dataclass

from grants import get_grant
from policies import PERMISSIONS, TASK_CONFIG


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

PERMISSIONS = {
    "analyst": {
        "read_report"
    },
    "manager": {
        "read_report",
        "share_report"
    },
}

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


def validate_grant(
    user: UserContext,
    grant_id: str,
    action: str,
    requested_tenant: str
) -> tuple[bool, str]:

    # 1. Validate grant existence
    try:
        grant = get_grant(grant_id)
    except sqlite3.Error:
        return False, "GRANT_STORE_UNAVAILABLE"

    if not grant:
        return False, "GRANT_NOT_FOUND"

    # 2. Validate grant ownership
    if grant["user_id"] != user.user_id:
        return False, "USER_MISMATCH"

    # 3. Validate tenant ownership
    if grant["tenant"] != user.tenant:
        return False, "GRANT_TENANT_MISMATCH"

    # 4. Validate requested resource
    if requested_tenant.strip().lower() != user.tenant:
        return False, "TENANT_MISMATCH"

    # 5. Validate revocation
    if grant["revoked"]:
        return False, "GRANT_REVOKED"

    # 6. Validate expiration
    if int(time.time()) >= grant["expires_at"]:
        return False, "GRANT_EXPIRED"

    # 7. Validate current role
    role_permissions = PERMISSIONS.get(
        user.role,
        set()
    )

    if action not in role_permissions:
        return False, "ROLE_DENIED"

    # 8. Validate task scope
    task_config = TASK_CONFIG.get(grant["task"])

    if not task_config:
        return False, "INVALID_TASK"

    if action not in task_config["allowed_tools"]:
        return False, "TASK_DENIED"

    # 9. Validate execution budget
    if action == "share_report":
        if grant["shares_left"] <= 0:
            return False, "BUDGET_EXHAUSTED"

    return True, "AUTHORIZED"