from dataclasses import dataclass


@dataclass(frozen=True)
class UserContext:
    user_id: str
    tenant: str
    role: str


CURRENT_USER = UserContext(
    user_id="user_101",
    tenant="acorn",
    role="analyst"
)


def authorize_report_access(
    user: UserContext,
    requested_tenant: str,
) -> bool:
    """
    Basic tenant-based authorization.
    In a real app, this would check a permissions table.
    """

    if user.tenant == requested_tenant.strip().lower():
        return True

    return False
