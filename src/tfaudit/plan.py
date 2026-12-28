"""Parse ``terraform show -json`` plan output into :class:`Resource` objects."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from tfaudit.model import Resource


def parse_plan(doc: dict[str, Any]) -> list[Resource]:
    """Extract planned resources from a decoded ``terraform show -json`` document.

    Reads ``resource_changes[].change.after`` (the planned state). Resources that are purely being
    destroyed carry a null ``after`` and are represented with an empty attribute map.
    """
    resources: list[Resource] = []
    for rc in doc.get("resource_changes", []):
        change = rc.get("change", {})
        actions = tuple(change.get("actions", []))
        if tuple(actions) == ("no-op",):
            continue
        after = change.get("after") or {}
        resources.append(
            Resource(
                address=rc.get("address", ""),
                type=rc.get("type", ""),
                name=rc.get("name", ""),
                actions=actions,
                after=after if isinstance(after, dict) else {},
            )
        )
    return resources


def load_plan(path: str | Path) -> list[Resource]:
    return parse_plan(json.loads(Path(path).read_text(encoding="utf-8")))
