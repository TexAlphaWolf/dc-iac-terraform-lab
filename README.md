# dc-iac-terraform-lab

`tfaudit` audits a Terraform plan against policy rules before it is applied. It reads the JSON that
`terraform show -json` emits, evaluates each planned resource against a rule set (required tags,
forbidden attribute values, open CIDRs, missing attributes), and reports findings with severities —
failing a CI gate when something crosses the line. The audit runs on the plan JSON alone, so it is
fully deterministic and testable without Terraform or any cloud credentials.

```
terraform plan -out plan.bin
terraform show -json plan.bin > plan.json
tfaudit analyze plan.json                 # text report; exit 1 if any finding is >= high
tfaudit analyze plan.json -f json --fail-on none
tfaudit dashboard plan.json -o audit.html
tfaudit rules                             # show the active policy
```

## What it does

- **Plan → findings.** Each planned resource (`resource_changes[].change.after`) is checked against
  the rules that match its type. Resources that are only being destroyed are skipped — nothing is
  being created to violate a policy.
- **Four kinds of check.** A rule can require attributes to be present, forbid specific attribute
  values, require tag keys, or deny CIDRs (found even when nested inside blocks/lists). The built-in
  policy covers common hygiene (required `env`/`owner` tags, no `0.0.0.0/0` ingress, no public S3 ACL,
  no world-writable local files); a YAML policy with `--policy` replaces it.
- **A gate for CI.** `analyze` exits non-zero when a finding meets `--fail-on` (default `high`), so it
  drops into a pipeline between `plan` and `apply`. Reports render as text, JSON, CSV, Markdown or an
  HTML dashboard.

## Measured behaviour

Reproduce with `tfaudit measure` (see [docs/results](docs/results/measure.md)):

- **Detection:** on a crafted plan the audit raises exactly the expected findings — **4 of 4**,
  precision **100%**, recall **100%**.
- **Regression trap:** **5/5** edge cases hold (destroy-only resource skipped, no-op change dropped,
  denied CIDR found when nested in a list, glob type matches a versioned name, non-dict tags handled
  safely).

![measurement](docs/results/measure.png)

## Install

```
pip install -e .             # core
pip install -e ".[measure]"  # + matplotlib, for the figure
```

`tfaudit` needs only the plan JSON; it does not run or depend on Terraform.

## Lab

[`lab/`](lab/) builds a self-contained container with Terraform and the `local` provider (no cloud
credentials): it runs `terraform plan`, exports it with `terraform show -json`, audits it with
`tfaudit`, and asserts that a world-writable file is flagged while a compliant one is not. See
[`lab/run_lab.sh`](lab/run_lab.sh) and [`lab/tf/main.tf`](lab/tf/main.tf).

## Documentation

- [Method](docs/method.md) — the plan format, the rule model, and how findings are measured.
- [Architecture](docs/architecture.md) — modules and data flow.
- [Limitations](docs/limitations.md) — scope and caveats.

## License

MIT — see [LICENSE](LICENSE).
