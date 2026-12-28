"""Shared fixtures: a terraform show -json plan with compliant and non-compliant resources."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest


def rc(address: str, rtype: str, name: str, actions: list[str], after: dict[str, Any] | None) -> dict[str, Any]:
    return {"address": address, "type": rtype, "name": name, "change": {"actions": actions, "after": after}}


PLAN: dict[str, Any] = {
    "format_version": "1.2",
    "resource_changes": [
        rc("aws_instance.good", "aws_instance", "good", ["create"], {"tags": {"env": "prod", "owner": "tex"}}),
        rc("aws_instance.bad", "aws_instance", "bad", ["create"], {"tags": {"env": "prod"}}),
        rc(
            "aws_security_group.open",
            "aws_security_group",
            "open",
            ["create"],
            {"ingress_cidr_blocks": ["0.0.0.0/0"], "tags": {"env": "p", "owner": "t"}},
        ),
        rc("local_file.world", "local_file", "world", ["create"], {"file_permission": "0777", "content": "x"}),
        rc("aws_instance.gone", "aws_instance", "gone", ["delete"], None),
    ],
}


@pytest.fixture
def plan_file(tmp_path: Path) -> Path:
    p = tmp_path / "plan.json"
    p.write_text(json.dumps(PLAN), encoding="utf-8")
    return p
