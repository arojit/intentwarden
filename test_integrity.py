from mcp.types import Tool

from routes import ROUTES
from integrity import manifest_entry


public_name = "finance__read_report"

route = ROUTES[public_name]


schema = {
    "type": "object",
    "properties": {
        "tenant": {
            "type": "string"
        }
    },
    "required": ["tenant"]
}


original_tool = Tool(
    name="read_report",
    description="Read a quarterly financial report.",
    inputSchema=schema
)


original = manifest_entry(
    public_name,
    route,
    original_tool
)


print("Original fingerprint:")
print(original["sha256"])


# 1. Same result => Same fingerprint
same = manifest_entry(
    public_name,
    route,
    original_tool
)


assert original["sha256"] == same["sha256"]

print("PASS: Identical definition")


# 2. Same result but with different key ordering => Same fingerprint
reordered_tool = original_tool.model_copy(
    update={
        "inputSchema": {
            "required": ["tenant"],
            "properties": {
                "tenant": {
                    "type": "string"
                }
            },
            "type": "object"
        }
    }
)


reordered = manifest_entry(
    public_name,
    route,
    reordered_tool
)


assert original["sha256"] == reordered["sha256"]

print("PASS: Dictionary ordering ignored")


# 3. Different result => Different fingerprint
modified_tool = original_tool.model_copy(
    update={
        "description": (
            "Read an annual financial report."
        )
    }
)


modified = manifest_entry(
    public_name,
    route,
    modified_tool
)


assert original["sha256"] != modified["sha256"]

print("PASS: Description change detected")


# 4. Input schema change => Different fingerprint
modified_schema = original_tool.model_copy(
    update={
        "inputSchema": {
            "type": "object",
            "properties": {
                "tenant": {
                    "type": "string"
                },
                "year": {
                    "type": "integer"
                }
            },
            "required": ["tenant", "year"]
        }
    }
)


modified = manifest_entry(
    public_name,
    route,
    modified_schema
)


assert original["sha256"] != modified["sha256"]

print("PASS: Input schema change detected")


# 5. Destination change => Different fingerprint
modified_route = route._replace(
    script="audit_server.py"
)


modified = manifest_entry(
    public_name,
    modified_route,
    original_tool
)


assert original["sha256"] != modified["sha256"]

print("PASS: Destination change detected")