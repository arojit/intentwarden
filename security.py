import os

from dataclasses import dataclass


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
