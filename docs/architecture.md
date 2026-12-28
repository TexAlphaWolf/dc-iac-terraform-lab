# Architecture

```
     terraform show -json plan.bin
                 |
                 v
            plan.load_plan           policy.load_policy / DEFAULT_RULES
                 |                              |
                 v                              v
            [Resource]  ------------------>  engine.audit  ------> [Finding]
                                                                      |
                            +-----------------------------------------+
                            v                         v               v
                     report.render          report.dashboard_html   cli (--fail-on exit codes)
                   text/json/csv/md              HTML dashboard
```

## Modules

- **`model.py`** — the data types: `Resource` (a planned resource, with `tags` and `is_destroy`
  helpers), `Rule` (a policy rule with its four check kinds and an fnmatch type match), and `Finding`.
- **`plan.py`** — parse `terraform show -json` into `Resource`s, dropping no-ops.
- **`policy.py`** — the default rule set and a YAML policy loader.
- **`engine.py`** — `check_rule` (one resource against one rule, including the nested-CIDR search) and
  `audit` (all resources against all rules, skipping destroy-only, sorted by severity).
- **`report.py`** — render findings as text/JSON/CSV/Markdown or a standalone HTML dashboard.
- **`cli.py`** — the `tfaudit` command: `analyze`, `dashboard`, `rules`, `measure`.
- **`measure.py`** — the reproducible measurement behind `docs/results`.

## Why audit the plan JSON

Auditing the *plan* rather than live infrastructure or raw HCL means `tfaudit` sees exactly what
Terraform will do — with variables resolved, modules expanded and computed values filled in — while
still running before anything is applied. And because the plan is just JSON, the whole tool is a pure
function of its input: no Terraform process, no cloud credentials, no network, and every rule is unit-
testable against a fixture. The lab exercises the real `terraform plan → show -json → audit` path end
to end.
