import logging
import re

from mcp.types import CallToolResult


logger = logging.getLogger(
    "intentwarden.dlp"
)

SENSITIVE_KEYS = {
    "password",
    "databasepassword",
    "apikey",
    "accesstoken",
    "clientsecret"
}

RULES = {
    "LAB_SECRET": re.compile(
        r"SYNTHETIC_(?:SECRET|TOKEN|PASSWORD)",
        re.IGNORECASE
    ),
    "BEARER": re.compile(
        r"\bBearer[ \t]+[A-Za-z0-9._~+/-]+=*",
        re.IGNORECASE
    ),
    "ASSIGNMENT": re.compile(
        r"""\b(?:password|api[_ -]?key|access[_ -]?token|client[_ -]?secret)["']?\s*[:=]\s*\S""",
        re.IGNORECASE
    ),
}


def inspect_text(
    value: str
) -> str | None:

    for rule_name, pattern in RULES.items():
        if pattern.search(value):
            return rule_name

    return None


def detect(
    value,
    depth: int = 0
) -> str | None:

    # 1. Limit recursion
    if depth > 20:
        return "DEPTH_LIMIT"

    # 2. Inspect string values
    if isinstance(value, str):
        return inspect_text(value)

    # 3. Inspect dictionary keys and values
    if isinstance(value, dict):
        for key, item in value.items():
            normalized_key = re.sub(
                r"[^a-z0-9]",
                "",
                key.lower()
            )

            if normalized_key in SENSITIVE_KEYS:
                return "SECRET_FIELD"

            # Inspect the key itself
            finding = inspect_text(key)

            if finding:
                return finding

            # Recursively inspect the value
            finding = detect(
                item,
                depth + 1
            )

            if finding:
                return finding

    # 4. Inspect list elements
    elif isinstance(value, list):
        for item in value:
            finding = detect(
                item,
                depth + 1
            )

            if finding:
                return finding

    # 5. No matching policy violation
    return None


def response_blocked(
    tool_name: str,
    result: CallToolResult
) -> bool:

    try:
        # Convert the MCP response to JSON-compatible data
        payload = result.model_dump(
            mode="json",
            by_alias=True
        )

        # Scan all response representations
        finding = detect(payload)

    except Exception:
        finding = "INSPECTION_FAILED"

    if finding:
        logger.warning(
            "DLP_BLOCK tool=%s rule=%s",
            tool_name,
            finding
        )

        return True

    return False

