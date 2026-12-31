import argparse
import json
import asyncio
import manifest


from grants import (
    initialize_db,
    issue_grant,
    revoke_grant,
    get_grant
)

from security import CURRENT_USER
from policies import TASK_CONFIG


def main():

    initialize_db()

    parser = argparse.ArgumentParser(
        description="IntentWarden Grant Manager"
    )

    commands = parser.add_subparsers(
        dest="command",
        required=True
    )

    # Issue command
    issue = commands.add_parser("issue")

    issue.add_argument(
        "task",
        choices=TASK_CONFIG.keys()
    )

    # Revoke command
    revoke = commands.add_parser("revoke")
    revoke.add_argument("grant_id")

    # Inspect command
    inspect = commands.add_parser("inspect")
    inspect.add_argument("grant_id")

    # Capture command
    commands.add_parser("capture")

    # Review command
    commands.add_parser("review")

    # Approve command
    approve = commands.add_parser("approve")
    approve.add_argument("review_id")

    args = parser.parse_args()

    if args.command == "issue":

        try:
            grant_id = issue_grant(
                user_id=CURRENT_USER.user_id,
                tenant=CURRENT_USER.tenant,
                role=CURRENT_USER.role,
                task=args.task
            )

            print("Grant issued successfully")
            print("Grant ID:", grant_id)

        except PermissionError as error:
            print("Access denied:", error)

    elif args.command == "revoke":

        success = revoke_grant(args.grant_id)

        if success:
            print("Grant revoked successfully")
        else:
            print("Grant not found or already revoked")

    elif args.command == "inspect":

        grant = get_grant(args.grant_id)

        if grant:
            print(json.dumps(grant, indent=4))
        else:
            print("Grant not found")
    
    elif args.command == "capture":
        asyncio.run(manifest.capture())

    elif args.command == "review":
        manifest.review()

    elif args.command == "approve":
        manifest.review(args.review_id)


if __name__ == "__main__":
    main()
