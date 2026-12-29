from grants import initialize_db, issue_grant
from security import UserContext, validate_grant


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


print("Grant ID:", grant_id)


# Test 1: Authorized access
print(
    "Test 1: Authorized access",
    validate_grant(
        manager,
        grant_id,
        "read_report",
        "acorn"
    )
)


# Test 2: Authorized sharing
print(
    "Test 2: Authorized sharing",
    validate_grant(
        manager,
        grant_id,
        "share_report",
        "acorn"
    )
)


# Test 3: Cross-tenant access
print(
    "Test 3: Cross-tenant access",
    validate_grant(
        manager,
        grant_id,
        "read_report",
        "birch"
    )
)


# Test 4: Another user
another_user = UserContext(
    user_id="user_102",
    tenant="acorn",
    role="manager"
)

print(
    "Test 4: Another user",
    validate_grant(
        another_user,
        grant_id,
        "read_report",
        "acorn"
    )
)


# Test 5: Role downgraded
downgraded_user = UserContext(
    user_id="user_101",
    tenant="acorn",
    role="analyst"
)

print(
    "Test 5: Role downgraded",
    validate_grant(
        downgraded_user,
        grant_id,
        "share_report",
        "acorn"
    )
)


# Test 6: Analyst requesting sharing grant
try:
    print("Test 6: Analyst requesting sharing grant")
    issue_grant(
        user_id="user_101",
        tenant="acorn",
        role="analyst",
        task="share_with_audit"
    )

except PermissionError as error:
    print(error)
except ValueError as error:
    print(error)