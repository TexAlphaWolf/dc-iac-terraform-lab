"""Render findings as text/JSON/CSV/Markdown or a standalone HTML dashboard."""

from __future__ import annotations

import csv
import html
import io
import json
from collections import Counter
from collections.abc import Iterable

from tfaudit.model import Finding

_SEV_COLOR = {
    "critical": "#7f1d1d",
    "high": "#b91c1c",
    "medium": "#b45309",
    "low": "#2563eb",
    "info": "#6b7280",
}


def _summary(findings: list[Finding]) -> dict[str, int]:
    c = Counter(f.severity for f in findings)
    return {"findings": len(findings), **{s: c.get(s, 0) for s in ("critical", "high", "medium", "low", "info")}}


def render(findings: Iterable[Finding], fmt: str = "text") -> str:
    findings = list(findings)
    if fmt == "json":
        return json.dumps({"summary": _summary(findings), "findings": [f.to_dict() for f in findings]}, indent=2)
    if fmt == "csv":
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow(["severity", "rule_id", "address", "message", "detail"])
        for f in findings:
            w.writerow([f.severity, f.rule_id, f.address, f.message, f.detail])
        return buf.getvalue()
    if fmt == "markdown":
        if not findings:
            return "# Terraform audit\n\nNo findings. \u2705\n"
        lines = ["# Terraform audit", "", "| Severity | Rule | Resource | Detail |", "| --- | --- | --- | --- |"]
        for f in findings:
            lines.append(f"| {f.severity} | {f.rule_id} | `{f.address}` | {f.detail} |")
        return "\n".join(lines) + "\n"

    # text
    if not findings:
        return "0 findings\n"
    out = [f"{len(findings)} findings"]
    for f in findings:
        out.append(f"{f.severity.upper():8} {f.rule_id:18} {f.address}  {f.detail}")
    return "\n".join(out) + "\n"


def dashboard_html(findings: Iterable[Finding], title: str = "Terraform audit") -> str:
    findings = list(findings)
    summ = _summary(findings)
    cards = f'<div class="kpi"><div class="n">{summ["findings"]}</div><div class="l">findings</div></div>'
    for sev in ("critical", "high", "medium", "low", "info"):
        if summ[sev]:
            cards += (
                f'<div class="kpi"><div class="n" style="color:{_SEV_COLOR[sev]}">{summ[sev]}</div>'
                f'<div class="l">{sev}</div></div>'
            )
    rows = ""
    for f in findings:
        rows += (
            f"<tr><td><span class='sev' style='background:{_SEV_COLOR.get(f.severity, '#888')}'>"
            f"{html.escape(f.severity)}</span></td><td>{html.escape(f.rule_id)}</td>"
            f"<td><code>{html.escape(f.address)}</code></td><td>{html.escape(f.detail)}</td></tr>"
        )
    if not rows:
        rows = "<tr><td colspan='4'>No findings.</td></tr>"
    return (
        '<!doctype html>\n<html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>{html.escape(title)}</title><style>"
        ":root{--bg:#fff;--fg:#111;--mut:#666;--line:#e5e7eb;--card:#f8fafc}"
        "@media(prefers-color-scheme:dark){:root{--bg:#0b0e14;--fg:#e6e6e6;--mut:#9aa4b2;--line:#222a37;--card:#121722}}"
        "body{background:var(--bg);color:var(--fg);font:15px/1.5 system-ui,sans-serif;margin:0;padding:24px}"
        "h1{font-size:20px;margin:0 0 16px}.kpis{display:flex;gap:12px;flex-wrap:wrap;margin-bottom:20px}"
        ".kpi{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 18px;min-width:84px}"
        ".kpi .n{font-size:26px;font-weight:700}.kpi .l{color:var(--mut);font-size:12px}"
        "table{border-collapse:collapse;width:100%;font-size:14px}"
        "th,td{text-align:left;padding:8px 10px;border-bottom:1px solid var(--line);vertical-align:top}"
        "th{color:var(--mut);font-weight:600}code{font-size:12px}"
        ".sev{color:#fff;border-radius:6px;padding:1px 8px;font-size:12px;font-weight:600}"
        "</style></head><body>"
        f"<h1>{html.escape(title)}</h1>"
        f'<div class="kpis">{cards}</div>'
        "<table><thead><tr><th>Severity</th><th>Rule</th><th>Resource</th><th>Detail</th></tr></thead>"
        f"<tbody>{rows}</tbody></table></body></html>"
    )
