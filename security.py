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


def authorize(
    user: UserContext,
    action: str,
    tenant: str
) -> bool:

    # Step 1: Tenant isolation
    if not user.tenant or tenant.strip().lower() != user.tenant:
        return False

    # Step 2: Retrieve role permissions
    permissions = PERMISSIONS.get(user.role, set())

    # Step 3: Validate requested action
    return action in permissions
