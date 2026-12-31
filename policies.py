FINANCE_READ = "finance__read_report"

FINANCE_SHARE = "finance__share_report"

AUDIT_READ = "audit__read_report"


READ_ACTIONS = {
    FINANCE_READ,
    AUDIT_READ
}


PERMISSIONS = {
    "analyst": {
        FINANCE_READ
    },
    "manager": {
        FINANCE_READ,
        FINANCE_SHARE,
        AUDIT_READ
    }
}


TASK_CONFIG = {
    "summary": {
        "allowed_tools": {
            FINANCE_READ
        },
        "shares_left": 0,
        "ttl": 300
    },
    "share_with_audit": {
        "allowed_tools": {
            FINANCE_READ,
            FINANCE_SHARE
        },
        "shares_left": 1,
        "ttl": 300
    },
    "audit_summary": {
        "allowed_tools": {
            AUDIT_READ
        },
        "shares_left": 0,
        "ttl": 300
    }
}
