"""A reproducible measurement of the audit engine: detection accuracy and a regression trap.

Everything is deterministic (crafted plans, no Terraform), so the numbers reproduce exactly on any
machine; only the recorded hardware line in ``machine.txt`` differs between runs.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from tfaudit import __version__, engine, plan
from tfaudit.policy import DEFAULT_RULES


def _rc(address: str, rtype: str, name: str, actions: list[str], after: dict[str, Any] | None) -> dict[str, Any]:
    return {"address": address, "type": rtype, "name": name, "change": {"actions": actions, "after": after}}


def _sample_plan() -> dict[str, Any]:
    tags_ok = {"env": "prod", "owner": "tex"}
    return {
        "format_version": "1.2",
        "resource_changes": [
            _rc("aws_instance.web", "aws_instance", "web", ["create"], {"tags": tags_ok}),
            _rc("aws_instance.bad", "aws_instance", "bad", ["create"], {"tags": {"env": "prod"}}),
            _rc(
                "aws_security_group.open",
                "aws_security_group",
                "open",
                ["create"],
                {"ingress_cidr_blocks": ["10.0.0.0/8", "0.0.0.0/0"], "tags": tags_ok},
            ),
            _rc("aws_s3_bucket.public", "aws_s3_bucket", "public", ["create"], {"acl": "public-read", "tags": tags_ok}),
            _rc("local_file.world", "local_file", "world", ["create"], {"file_permission": "0777", "content": "x"}),
            _rc("local_file.ok", "local_file", "ok", ["create"], {"file_permission": "0644", "content": "x"}),
            # destroy-only: missing tags, but nothing is created -> must be ignored
            _rc("aws_instance.gone", "aws_instance", "gone", ["delete"], None),
            # no-op: parser drops it entirely
            _rc("aws_instance.same", "aws_instance", "same", ["no-op"], {"tags": {}}),
        ],
    }


def detection() -> dict[str, object]:
    resources = plan.parse_plan(_sample_plan())
    findings = engine.audit(resources, DEFAULT_RULES)
    detected = {(f.address, f.rule_id) for f in findings}
    expected = {
        ("aws_instance.bad", "required-tags"),
        ("aws_security_group.open", "no-open-ingress"),
        ("aws_s3_bucket.public", "s3-no-public-acl"),
        ("local_file.world", "file-no-world-write"),
    }
    tp = len(detected & expected)
    precision = tp / len(detected) if detected else 0.0
    recall = tp / len(expected) if expected else 0.0
    return {
        "detected": len(detected),
        "expected": len(expected),
        "precision": precision,
        "recall": recall,
        "ok": detected == expected,
    }


def trap() -> dict[str, object]:
    cases: dict[str, bool] = {}

    # a destroy-only resource is never flagged, even when non-compliant
    r = plan.parse_plan({"resource_changes": [_rc("aws_instance.x", "aws_instance", "x", ["delete"], None)]})
    cases["destroy_skipped"] = engine.audit(r, DEFAULT_RULES) == []

    # a no-op change is dropped by the parser
    r = plan.parse_plan({"resource_changes": [_rc("aws_instance.x", "aws_instance", "x", ["no-op"], {"tags": {}})]})
    cases["noop_dropped"] = r == []

    # a denied CIDR nested inside a list is still found
    r = plan.parse_plan(
        {
            "resource_changes": [
                _rc(
                    "aws_security_group.x",
                    "aws_security_group",
                    "x",
                    ["create"],
                    {"ingress_cidr_blocks": [["0.0.0.0/0"]], "tags": {"env": "p", "owner": "t"}},
                )
            ]
        }
    )
    cases["nested_cidr_found"] = any(f.rule_id == "no-open-ingress" for f in engine.audit(r, DEFAULT_RULES))

    # a glob resource_type matches a versioned type name
    r = plan.parse_plan(
        {
            "resource_changes": [
                _rc(
                    "aws_s3_bucket_v2.x",
                    "aws_s3_bucket_v2",
                    "x",
                    ["create"],
                    {"acl": "public-read", "tags": {"env": "p", "owner": "t"}},
                )
            ]
        }
    )
    cases["glob_matches_v2"] = any(f.rule_id == "s3-no-public-acl" for f in engine.audit(r, DEFAULT_RULES))

    # a non-dict tags value is treated as "no tags" (so required-tags fires) rather than crashing
    r = plan.parse_plan(
        {"resource_changes": [_rc("aws_instance.x", "aws_instance", "x", ["create"], {"tags": "oops"})]}
    )
    cases["tags_not_dict_safe"] = any(f.rule_id == "required-tags" for f in engine.audit(r, DEFAULT_RULES))

    return {"cases": len(cases), "passed": sum(cases.values()), "ok": all(cases.values()), "detail": cases}


def write_bench(bench_dir: Path) -> None:
    bench_dir.mkdir(parents=True, exist_ok=True)
    (bench_dir / "plan.json").write_text(json.dumps(_sample_plan(), indent=2) + "\n", encoding="utf-8")


def measure(bench_dir: Path | None = None) -> dict[str, object]:
    if bench_dir is not None:
        write_bench(bench_dir)
    return {"tfaudit": __version__, "detection": detection(), "trap": trap()}


def headline(data: dict[str, object]) -> str:
    d = data["detection"]
    t = data["trap"]
    return (
        f"detection {'ok' if d['ok'] else 'FAIL'} "  # type: ignore[index]
        f"({d['detected']}/{d['expected']}, P={d['precision'] * 100:.0f}% R={d['recall'] * 100:.0f}%); "  # type: ignore[index]
        f"trap {t['passed']}/{t['cases']}"  # type: ignore[index]
    )


def to_markdown(data: dict[str, object]) -> str:
    d = data["detection"]
    t = data["trap"]
    return "\n".join(
        [
            "# Measurement",
            "",
            f"tfaudit {data['tfaudit']}.",
            "",
            "## Detection",
            "",
            f"On a crafted plan the audit raises exactly the expected findings "
            f"(**{d['detected']} of {d['expected']}**, precision **{d['precision'] * 100:.0f}%**, "  # type: ignore[index]
            f"recall **{d['recall'] * 100:.0f}%**): **{'match' if d['ok'] else 'MISMATCH'}**.",  # type: ignore[index]
            "",
            "## Regression trap",
            "",
            f"**{t['passed']}/{t['cases']}** edge cases pass: destroy-only resource skipped, no-op change "  # type: ignore[index]
            f"dropped, denied CIDR found when nested in a list, glob type matches a versioned name, "
            f"non-dict tags handled safely.",
            "",
        ]
    )


def figure(data: dict[str, object], path: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    resources = plan.parse_plan(_sample_plan())
    findings = engine.audit(resources, DEFAULT_RULES)
    by_sev: dict[str, int] = {}
    for f in findings:
        by_sev[f.severity] = by_sev.get(f.severity, 0) + 1
    trap_detail = data["trap"]["detail"]  # type: ignore[index]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4))

    sevs = [s for s in ("critical", "high", "medium", "low", "info") if s in by_sev]
    ax1.bar(sevs, [by_sev[s] for s in sevs], color="#b45309")
    ax1.set_title("Findings by severity (sample plan)")
    ax1.set_ylabel("count")

    labels = list(trap_detail)
    ax2.barh(
        range(len(labels)),
        [1 if trap_detail[k] else 0 for k in labels],
        color=["#15803d" if trap_detail[k] else "#b91c1c" for k in labels],
    )
    ax2.set_yticks(range(len(labels)))
    ax2.set_yticklabels(labels, fontsize=8)
    ax2.set_xlim(0, 1.1)
    ax2.set_title(f"Trap cases ({sum(trap_detail.values())}/{len(trap_detail)})")
    ax2.invert_yaxis()

    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)


def write(data: dict[str, object], out_dir: Path, make_figure: bool = True) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "measure.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    (out_dir / "measure.md").write_text(to_markdown(data), encoding="utf-8")
    if make_figure:
        figure(data, out_dir / "measure.png")
