from grants import initialize_db, issue_grant

from security import (
    UserContext,
    authorize_and_reserve
)


initialize_db()


manager = UserContext(
    user_id="user_101",
    tenant="acorn",
    role="manager"
)


grant_id = issue_grant(
    user_id=manager.user_id,
    tenant=manager.tenant,
    role=manager.role,
    task="share_with_audit"
)


for i in range(5):

    result = authorize_and_reserve(
        manager,
        grant_id,
        "share_report",
        "acorn"
    )

    print(f"Request {i + 1}: {result}")
