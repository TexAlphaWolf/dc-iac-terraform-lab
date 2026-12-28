# Security Policy

## Reporting

Please report security issues privately via GitHub's "Report a vulnerability" (Security tab) rather
than opening a public issue. I aim to respond within a few days.

## Notes on scope

- **No execution, no credentials.** `tfaudit` parses a plan JSON file. It does not run Terraform,
  reach the network, or read cloud credentials; the lab runs Terraform with the local provider only.
- **Plans and policies are untrusted input.** The plan JSON and the YAML policy are parsed with the
  standard library and `yaml.safe_load`. All strings rendered into the HTML dashboard are HTML-escaped.
- **Secrets in plans.** A Terraform plan can contain sensitive values. `tfaudit` reads but never
  transmits them, and findings quote only attribute names and the specific offending value a rule
  tests for (e.g. a file permission), not whole attribute dumps. Treat plan JSON files as sensitive.

## Supported versions

Fixes land on the latest `1.x` release.
