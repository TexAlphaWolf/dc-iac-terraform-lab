"""Core data types: planned resources, policy rules, and findings."""

from __future__ import annotations

from dataclasses import dataclass, field
from fnmatch import fnmatch
from typing import Any

SEVERITIES = ("critical", "high", "medium", "low", "info")


@dataclass(frozen=True)
class Resource:
    """One resource as it will look after the plan is applied."""

    address: str
    type: str
    name: str
    actions: tuple[str, ...]
    after: dict[str, Any] = field(default_factory=dict)

    @property
    def is_destroy(self) -> bool:
        return tuple(self.actions) == ("delete",)

    @property
    def tags(self) -> dict[str, Any]:
        t = self.after.get("tags")
        return t if isinstance(t, dict) else {}


@dataclass(frozen=True)
class Finding:
    rule_id: str
    address: str
    severity: str
    message: str
    detail: str = ""

    def to_dict(self) -> dict[str, str]:
        return {
            "rule_id": self.rule_id,
            "address": self.address,
            "severity": self.severity,
            "message": self.message,
            "detail": self.detail,
        }


@dataclass(frozen=True)
class Rule:
    """A policy rule. It applies to resources whose type matches ``resource_type`` (an fnmatch glob).

    A resource violates the rule when any of the configured checks fail:
    - ``require_attributes``: each named attribute must be present and non-null in ``after``.
    - ``forbidden_values``: an attribute must not equal one of the listed values.
    - ``require_tags``: ``after.tags`` must contain each listed key.
    - ``denied_cidrs``: a (possibly nested) attribute must not contain any of the listed CIDRs.
    """

    id: str
    severity: str
    message: str
    resource_type: str = "*"
    require_attributes: tuple[str, ...] = ()
    forbidden_values: dict[str, tuple[Any, ...]] = field(default_factory=dict)
    require_tags: tuple[str, ...] = ()
    denied_cidrs: dict[str, tuple[str, ...]] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.severity not in SEVERITIES:
            raise ValueError(f"bad severity: {self.severity}")

    def applies_to(self, resource: Resource) -> bool:
        return fnmatch(resource.type, self.resource_type)
