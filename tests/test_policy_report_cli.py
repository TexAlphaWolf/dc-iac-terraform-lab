"""Policy loading, report renderers, the dashboard, and the CLI."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tfaudit import cli, engine, plan, report
from tfaudit.cli import main
from tfaudit.policy import DEFAULT_RULES, load_policy


def _findings(plan_file: Path):  # type: ignore[no-untyped-def]
    return engine.audit(plan.load_plan(plan_file), DEFAULT_RULES)


def test_load_policy_custom(tmp_path: Path) -> None:
    p = tmp_path / "pol.yaml"
    p.write_text(
        "rules:\n"
        "  - id: no-public\n"
        "    severity: critical\n"
        "    message: no public bucket\n"
        "    resource_type: aws_s3_bucket\n"
        "    forbidden_values: {acl: [public-read]}\n"
        "    require_tags: [env]\n"
        "    denied_cidrs: {cidr: ['0.0.0.0/0']}\n"
        "    require_attributes: [name]\n",
        encoding="utf-8",
    )
    rules = load_policy(p)
    assert len(rules) == 1 and rules[0].severity == "critical" and rules[0].require_tags == ("env",)


def test_load_policy_defaults(tmp_path: Path) -> None:
    p = tmp_path / "empty.yaml"
    p.write_text("rules: []\n", encoding="utf-8")
    assert load_policy(p) == DEFAULT_RULES


def test_render_formats(plan_file: Path) -> None:
    f = _findings(plan_file)
    assert "findings" in report.render(f, "text")
    assert json.loads(report.render(f, "json"))["summary"]["findings"] == len(f)
    assert report.render(f, "csv").startswith("severity,rule_id,")
    assert report.render(f, "markdown").startswith("# Terraform audit")


def test_render_empty() -> None:
    assert "No findings" in report.render([], "markdown")
    assert "0 findings" in report.render([], "text")


def test_dashboard(plan_file: Path) -> None:
    html = report.dashboard_html(_findings(plan_file), title="IaC")
    assert html.startswith("<!doctype html>") and "IaC" in html and "aws_security_group.open" in html


def test_dashboard_empty() -> None:
    assert "No findings." in report.dashboard_html([])


def test_cli_analyze(plan_file: Path, tmp_path: Path) -> None:
    out = tmp_path / "a.json"
    assert main(["analyze", str(plan_file), "-f", "json", "-o", str(out), "--fail-on", "none"]) == 0
    assert json.loads(out.read_text(encoding="utf-8"))["summary"]["findings"] >= 3


def test_cli_analyze_fail_on(plan_file: Path) -> None:
    assert main(["analyze", str(plan_file), "--fail-on", "high"]) == 1  # open SG + public bucket are high
    assert main(["analyze", str(plan_file), "--fail-on", "critical"]) == 0  # nothing critical


def test_cli_analyze_missing(tmp_path: Path) -> None:
    assert main(["analyze", str(tmp_path / "nope.json")]) == 2


def test_cli_dashboard(plan_file: Path, tmp_path: Path) -> None:
    out = tmp_path / "d.html"
    assert main(["dashboard", str(plan_file), "-o", str(out)]) == 0
    assert out.read_text(encoding="utf-8").startswith("<!doctype html>")
    assert main(["dashboard", str(tmp_path / "nope.json"), "-o", str(tmp_path / "x.html")]) == 2


def test_cli_rules(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["rules"]) == 0
    assert "rules" in capsys.readouterr().out
    assert main(["rules", "-f", "json"]) == 0
    assert '"resource_type"' in capsys.readouterr().out


def test_cli_rules_policy(tmp_path: Path) -> None:
    p = tmp_path / "pol.yaml"
    p.write_text("rules:\n  - {id: x, severity: low, message: m, resource_type: 'null_resource'}\n", encoding="utf-8")
    assert main(["rules", "--policy", str(p)]) == 0


def test_cli_measure(tmp_path: Path) -> None:
    assert main(["measure", "--bench", str(tmp_path / "b"), "--out", str(tmp_path / "r"), "--no-figure"]) == 0
    assert (tmp_path / "r" / "measure.json").exists()


def test_emit_stdout(capsys: pytest.CaptureFixture[str]) -> None:
    cli._emit("x\n", None)
    assert capsys.readouterr().out == "x\n"
