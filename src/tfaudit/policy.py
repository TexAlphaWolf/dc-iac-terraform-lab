"""The default policy and a YAML policy loader."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from tfaudit.model import Rule

DEFAULT_RULES: tuple[Rule, ...] = (
    Rule(
        id="required-tags",
        severity="medium",
        message="resource is missing required tags",
        resource_type="aws_*",
        require_tags=("env", "owner"),
    ),
    Rule(
        id="no-open-ingress",
        severity="high",
        message="security group allows ingress from anywhere",
        resource_type="aws_security_group",
        denied_cidrs={"cidr_blocks": ("0.0.0.0/0",), "ingress_cidr_blocks": ("0.0.0.0/0",)},
    ),
    Rule(
        id="s3-no-public-acl",
        severity="high",
        message="S3 bucket uses a public ACL",
        resource_type="aws_s3_bucket*",
        forbidden_values={"acl": ("public-read", "public-read-write")},
    ),
    Rule(
        id="file-no-world-write",
        severity="medium",
        message="local file is world-writable",
        resource_type="local_file",
        require_attributes=("file_permission",),
        forbidden_values={"file_permission": ("0777", "0666")},
    ),
)


def _rule_from(item: dict[str, Any]) -> Rule:
    return Rule(
        id=str(item["id"]),
        severity=str(item.get("severity", "medium")),
        message=str(item.get("message", item["id"])),
        resource_type=str(item.get("resource_type", "*")),
        require_attributes=tuple(item.get("require_attributes", ())),
        forbidden_values={k: tuple(v) for k, v in (item.get("forbidden_values") or {}).items()},
        require_tags=tuple(item.get("require_tags", ())),
        denied_cidrs={k: tuple(v) for k, v in (item.get("denied_cidrs") or {}).items()},
    )


def load_policy(path: str | Path) -> tuple[Rule, ...]:
    """Load rules from a YAML file; falls back to the default rules when the file has no ``rules``."""
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    items = data.get("rules")
    if not items:
        return DEFAULT_RULES
    return tuple(_rule_from(i) for i in items)
