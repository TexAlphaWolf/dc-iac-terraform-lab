"""Plan parsing and the audit engine."""

from __future__ import annotations

import pytest

from tfaudit import engine, plan
from tfaudit.model import Resource, Rule
from tfaudit.policy import DEFAULT_RULES


def _res(rtype: str, after: dict, actions: tuple[str, ...] = ("create",)) -> Resource:  # type: ignore[type-arg]
    return Resource(address=f"{rtype}.x", type=rtype, name="x", actions=actions, after=after)


def test_parse_plan_skips_noop() -> None:
    doc = {
        "resource_changes": [
            {"address": "a.x", "type": "a", "name": "x", "change": {"actions": ["no-op"], "after": {}}},
            {"address": "a.y", "type": "a", "name": "y", "change": {"actions": ["create"], "after": {"k": 1}}},
        ]
    }
    res = plan.parse_plan(doc)
    assert [r.name for r in res] == ["y"]


def test_parse_plan_destroy_null_after() -> None:
    doc = {
        "resource_changes": [
            {"address": "a.x", "type": "a", "name": "x", "change": {"actions": ["delete"], "after": None}}
        ]
    }
    r = plan.parse_plan(doc)[0]
    assert r.is_destroy and r.after == {}


def test_rule_bad_severity() -> None:
    with pytest.raises(ValueError, match="bad severity"):
        Rule(id="x", severity="nope", message="m")


def test_require_tags() -> None:
    rule = Rule(id="t", severity="medium", message="m", resource_type="aws_*", require_tags=("env", "owner"))
    assert engine.check_rule(_res("aws_instance", {"tags": {"env": "p"}}), rule)  # missing owner
    assert not engine.check_rule(_res("aws_instance", {"tags": {"env": "p", "owner": "t"}}), rule)


def test_forbidden_values_and_require_attributes() -> None:
    rule = Rule(
        id="f",
        severity="medium",
        message="m",
        resource_type="local_file",
        require_attributes=("file_permission",),
        forbidden_values={"file_permission": ("0777",)},
    )
    assert len(engine.check_rule(_res("local_file", {"file_permission": "0777"}), rule)) == 1
    assert len(engine.check_rule(_res("local_file", {}), rule)) == 1  # missing attribute
    assert not engine.check_rule(_res("local_file", {"file_permission": "0644"}), rule)


def test_denied_cidrs_nested() -> None:
    rule = Rule(
        id="c",
        severity="high",
        message="m",
        resource_type="aws_security_group",
        denied_cidrs={"ingress": ("0.0.0.0/0",)},
    )
    nested = _res("aws_security_group", {"ingress": [{"cidr_blocks": ["10.0.0.0/8", "0.0.0.0/0"]}]})
    assert engine.check_rule(nested, rule)
    assert not engine.check_rule(_res("aws_security_group", {"ingress": ["10.0.0.0/8"]}), rule)


def test_audit_skips_destroy_and_sorts(plan_file) -> None:  # type: ignore[no-untyped-def]
    findings = engine.audit(plan.load_plan(plan_file), DEFAULT_RULES)
    assert all("gone" not in f.address for f in findings)  # destroy-only skipped
    sev = [f.severity for f in findings]
    assert sev == sorted(sev, key=["critical", "high", "medium", "low", "info"].index)  # high before medium


def test_tags_non_dict_safe() -> None:
    r = _res("aws_instance", {"tags": "oops"})
    assert r.tags == {}
