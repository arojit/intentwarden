PERMISSIONS = {
    "analyst": {
        "read_report"
    },
    "manager": {
        "read_report",
        "share_report"
    }
}


TASK_CONFIG = {
    "summary": {
        "allowed_tools": {
            "read_report"
        },
        "shares_left": 0,
        "ttl": 300
    },

    "share_with_audit": {
        "allowed_tools": {
            "read_report",
            "share_report"
        },
        "shares_left": 1,
        "ttl": 300
    }
}
