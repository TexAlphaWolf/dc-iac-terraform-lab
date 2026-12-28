# Method

## The plan

`tfaudit` consumes the JSON that Terraform produces from a saved plan:

```
terraform plan -out plan.bin
terraform show -json plan.bin > plan.json
```

That document has a `resource_changes` array; each entry carries an `address`, a `type`, a `name`,
and a `change` with `actions` (e.g. `["create"]`, `["update"]`, `["delete"]`, `["no-op"]`) and an
`after` object holding the resource's planned attributes. `tfaudit` audits `after` — the state the
resource *will* have — so problems are caught before `apply`.

Two cases are handled up front:

- **no-op** changes are dropped by the parser (nothing is changing).
- **destroy-only** resources (`actions == ["delete"]`, `after == null`) are parsed but skipped by the
  engine: a resource being removed cannot violate a creation policy.

## The rule model

A rule applies to resources whose `type` matches its `resource_type` (an fnmatch glob, e.g. `aws_*` or
`aws_s3_bucket*`). A resource violates the rule when any configured check fails:

- **require_attributes** — each named attribute must be present and non-null in `after`.
- **forbidden_values** — an attribute must not equal any of the listed values (e.g. `file_permission`
  not `0777`).
- **require_tags** — `after.tags` must contain each listed key.
- **denied_cidrs** — a named attribute must not contain any of the listed CIDRs. The search walks
  nested lists and maps, so `0.0.0.0/0` is found whether it sits in `cidr_blocks` directly or inside
  an `ingress` block.

Each failed check becomes a `Finding` carrying the rule's id, severity and message plus a specific
detail (which attribute, tag or CIDR). Findings are sorted by severity, then address, then rule.

## The default policy

The built-in rules encode common hygiene: AWS resources must carry `env` and `owner` tags; security
groups must not open ingress to `0.0.0.0/0`; S3 buckets must not use a public ACL; local files must
not be world-writable. A YAML file passed with `--policy` replaces the whole set.

## The gate

`tfaudit analyze --fail-on <severity>` exits `1` when any finding is at or above that severity
(default `high`), `2` on a usage error (such as a missing plan file), and `0` otherwise — so it sits
cleanly between `terraform plan` and `terraform apply` in a pipeline.

## Measurement

`tfaudit measure` audits a crafted plan whose expected findings are known, and reports precision and
recall against that ground truth, plus a set of regression-trap edge cases. Being built from a fixed
in-memory plan, the numbers are identical on every machine.
