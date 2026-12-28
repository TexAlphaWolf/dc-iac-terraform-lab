"""Evaluate planned resources against policy rules to produce findings."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from tfaudit.model import Finding, Resource, Rule


def _iter_strings(value: Any) -> Iterable[str]:
    """Yield every string found inside a (possibly nested) attribute value."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for v in value.values():
            yield from _iter_strings(v)
    elif isinstance(value, (list, tuple)):
        for v in value:
            yield from _iter_strings(v)


def check_rule(resource: Resource, rule: Rule) -> list[Finding]:
    """Return a finding for each way ``resource`` violates ``rule`` (empty if compliant)."""
    findings: list[Finding] = []

    def add(detail: str) -> None:
        findings.append(Finding(rule.id, resource.address, rule.severity, rule.message, detail))

    for attr in rule.require_attributes:
        if resource.after.get(attr) is None:
            add(f"missing required attribute: {attr}")

    for attr, forbidden in rule.forbidden_values.items():
        if resource.after.get(attr) in forbidden:
            add(f"{attr} has forbidden value {resource.after.get(attr)!r}")

    for key in rule.require_tags:
        if key not in resource.tags:
            add(f"missing required tag: {key}")

    for attr, cidrs in rule.denied_cidrs.items():
        present = set(_iter_strings(resource.after.get(attr)))
        for cidr in cidrs:
            if cidr in present:
                add(f"{attr} contains denied CIDR {cidr}")

    return findings


_SEV_ORDER = {s: i for i, s in enumerate(("critical", "high", "medium", "low", "info"))}


def audit(resources: Iterable[Resource], rules: Iterable[Rule]) -> list[Finding]:
    """Audit resources against rules. Destroy-only resources are skipped (nothing is created)."""
    rules = list(rules)
    findings: list[Finding] = []
    for resource in resources:
        if resource.is_destroy:
            continue
        for rule in rules:
            if rule.applies_to(resource):
                findings.extend(check_rule(resource, rule))
    findings.sort(key=lambda f: (_SEV_ORDER.get(f.severity, 99), f.address, f.rule_id))
    return findings
