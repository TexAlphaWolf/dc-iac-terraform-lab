"""The ``tfaudit`` command line."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from tfaudit import __version__, engine, plan, report
from tfaudit.model import SEVERITIES, Rule
from tfaudit.policy import DEFAULT_RULES, load_policy

_SEV_ORDER = {s: i for i, s in enumerate(SEVERITIES)}


def _emit(text: str, out: str | None) -> None:
    if out:
        Path(out).write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)


def _rules(args: argparse.Namespace) -> tuple[Rule, ...]:
    return load_policy(args.policy) if getattr(args, "policy", None) else DEFAULT_RULES


def cmd_analyze(args: argparse.Namespace) -> int:
    try:
        resources = plan.load_plan(args.plan)
    except FileNotFoundError:
        sys.stderr.write(f"no such file: {args.plan}\n")
        return 2
    findings = engine.audit(resources, _rules(args))
    _emit(report.render(findings, args.format), args.out)
    if args.fail_on != "none":
        limit = _SEV_ORDER[args.fail_on]
        if any(_SEV_ORDER.get(f.severity, 99) <= limit for f in findings):
            return 1
    return 0


def cmd_dashboard(args: argparse.Namespace) -> int:
    try:
        resources = plan.load_plan(args.plan)
    except FileNotFoundError:
        sys.stderr.write(f"no such file: {args.plan}\n")
        return 2
    findings = engine.audit(resources, _rules(args))
    Path(args.out).write_text(report.dashboard_html(findings, title=args.title), encoding="utf-8")
    sys.stdout.write(f"wrote {args.out}\n")
    return 0


def cmd_rules(args: argparse.Namespace) -> int:
    rules = _rules(args)
    if args.format == "json":
        sys.stdout.write(
            json.dumps(
                [
                    {
                        "id": r.id,
                        "severity": r.severity,
                        "resource_type": r.resource_type,
                        "message": r.message,
                    }
                    for r in rules
                ],
                indent=2,
            )
            + "\n"
        )
    else:
        sys.stdout.write(f"{len(rules)} rules\n")
        for r in rules:
            sys.stdout.write(f"  {r.severity.upper():8} {r.id:18} [{r.resource_type}] {r.message}\n")
    return 0


def cmd_measure(args: argparse.Namespace) -> int:
    from tfaudit import measure

    data = measure.measure(Path(args.bench))
    measure.write(data, Path(args.out), make_figure=not args.no_figure)
    sys.stdout.write(measure.headline(data) + "\n")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="tfaudit", description="Audit Terraform plans against policy rules.")
    p.add_argument("--version", action="version", version=f"tfaudit {__version__}")
    sub = p.add_subparsers(dest="command", required=True)

    a = sub.add_parser("analyze", help="audit a terraform show -json plan")
    a.add_argument("plan", help="path to a `terraform show -json` plan file")
    a.add_argument("--policy", help="YAML policy (defaults to the built-in rules)")
    a.add_argument("-f", "--format", choices=["text", "json", "csv", "markdown"], default="text")
    a.add_argument("-o", "--out", help="write to a file instead of stdout")
    a.add_argument("--fail-on", choices=["critical", "high", "medium", "low", "info", "none"], default="high")
    a.set_defaults(func=cmd_analyze)

    d = sub.add_parser("dashboard", help="write an HTML dashboard")
    d.add_argument("plan")
    d.add_argument("--policy")
    d.add_argument("-o", "--out", required=True)
    d.add_argument("--title", default="Terraform audit")
    d.set_defaults(func=cmd_dashboard)

    r = sub.add_parser("rules", help="show the active rules")
    r.add_argument("--policy")
    r.add_argument("-f", "--format", choices=["text", "json"], default="text")
    r.set_defaults(func=cmd_rules)

    m = sub.add_parser("measure", help="run the reproducible measurement")
    m.add_argument("--bench", default="bench")
    m.add_argument("--out", default="docs/results")
    m.add_argument("--no-figure", action="store_true")
    m.set_defaults(func=cmd_measure)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
