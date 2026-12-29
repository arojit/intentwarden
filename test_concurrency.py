from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from grants import initialize_db, issue_grant
from security import UserContext, authorize_and_reserve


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


barrier = Barrier(10)


def execute_request(request_id):

    barrier.wait()

    result = authorize_and_reserve(
        manager,
        grant_id,
        "share_report",
        "acorn"
    )

    print(f"Request {request_id}: {result}")

    return result


with ThreadPoolExecutor(max_workers=10) as executor:

    results = list(
        executor.map(execute_request, range(1, 11))
    )


allowed = sum(
    1 for success, reason in results if success
)

denied = len(results) - allowed


print("\nTotal allowed:", allowed)
print("Total denied:", denied)


assert allowed == 1
assert denied == 9

print("Concurrency test passed")
