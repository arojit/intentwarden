import hashlib
import json

from mcp.types import Tool

from routes import Route


def serialize_definition(
    payload: dict
) -> bytes:

    return json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False
    ).encode("utf-8")


def generate_fingerprint(
    payload: dict
) -> str:

    serialized = serialize_definition(
        payload
    )

    return hashlib.sha256(
        serialized
    ).hexdigest()


def manifest_entry(
    public_name: str,
    route: Route,
    tool: Tool
) -> dict:

    # Validate trusted routing metadata
    if route.action != public_name:
        raise ValueError(
            "Route action mismatch"
        )

    if route.tool != tool.name:
        raise ValueError(
            "Upstream tool name mismatch"
        )

    # Capture complete advertised definition
    definition = tool.model_dump(
        mode="json",
        by_alias=True,
        exclude_none=True
    )

    payload = {
        "version": 1,
        "public_name": public_name,
        "server": route.script,
        "definition": definition
    }

    fingerprint = generate_fingerprint(
        payload
    )

    return {
        "payload": payload,
        "sha256": fingerprint
    }