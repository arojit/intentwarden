import asyncio
import difflib
import json

from pathlib import Path
from tempfile import NamedTemporaryFile

from mcp.types import Tool

from connections import open_sessions

from integrity import (
    generate_fingerprint,
    manifest_entry
)

from routes import ROUTES


ROOT = Path(__file__).resolve().parent

CANDIDATE = ROOT / "candidate.json"

APPROVED = ROOT / "approved.json"

def save(path, data):

    with NamedTemporaryFile(
        mode="w",
        dir=ROOT,
        delete=False,
        encoding="utf-8"
    ) as file:

        json.dump(
            data,
            file,
            indent=2,
            sort_keys=True
        )

        file.write("\n")

    Path(file.name).replace(path)


async def capture():

    catalogs = {}

    async with open_sessions() as sessions:

        scripts = {
            route.script
            for route in ROUTES.values()
        }

        for script in sorted(scripts):

            if script not in sessions:

                raise ValueError(
                    f"Unavailable server: {script}"
                )

            session = sessions[script]

            async with asyncio.timeout(5):

                page = await session.list_tools()

            tools = {
                tool.name: tool
                for tool in page.tools
            }

            if page.nextCursor is not None:

                raise ValueError(
                    f"Incomplete catalog: {script}"
                )

            if len(tools) != len(page.tools):

                raise ValueError(
                    f"Duplicate tool names: {script}"
                )

            catalogs[script] = tools

    entries = {}

    for name, route in ROUTES.items():

        tool = catalogs[route.script].get(
            route.tool
        )

        if tool is None:

            raise ValueError(
                f"Missing registered tool: {name}"
            )

        entries[name] = manifest_entry(
            name,
            route,
            tool
        )

    save(CANDIDATE, entries)

    print(
        "Captured",
        len(entries),
        "registered tools"
    )

def load(path):

    data = json.loads(
        path.read_text(
            encoding="utf-8"
        )
    )

    if not data or set(data) != set(ROUTES):

        raise ValueError(
            "Unexpected route set"
        )

    for name, route in ROUTES.items():

        entry = data[name]

        tool = Tool.model_validate(
            entry["payload"]["definition"]
        )

        expected = manifest_entry(
            name,
            route,
            tool
        )

        if entry != expected:

            raise ValueError(
                f"Invalid manifest entry: {name}"
            )

    return data

def review(token=None):

    if APPROVED.exists():

        old = load(APPROVED)

    else:

        old = {}

    new = load(CANDIDATE)

    if old == new:

        print("No changes detected")

        return

    # Bind the review to both snapshots
    digest = generate_fingerprint({
        "before": old,
        "after": new
    })

    if token is None:

        def lines(data):

            return json.dumps(
                data,
                indent=2,
                sort_keys=True
            ).splitlines()

        diff = difflib.unified_diff(
            lines(old),
            lines(new),
            fromfile="approved",
            tofile="candidate",
            lineterm=""
        )

        print("\n".join(diff))

        print("\nReview ID:", digest)

        return

    # Verify exact reviewed snapshot
    if token != digest:

        raise ValueError(
            "Snapshot changed or incorrect review ID. "
            "Review again."
        )

    save(APPROVED, new)

    print(
        "Approved",
        len(new),
        "tools"
    )
