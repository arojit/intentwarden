from typing import NamedTuple


class Route(NamedTuple):
    script: str
    tool: str
    action: str


ROUTES = {
    "finance__read_report": Route(
        script="server.py",
        tool="read_report",
        action="finance__read_report"
    ),

    "finance__share_report": Route(
        script="server.py",
        tool="share_report",
        action="finance__share_report"
    ),

    "audit__read_report": Route(
        script="audit_server.py",
        tool="read_report",
        action="audit__read_report"
    )
}
