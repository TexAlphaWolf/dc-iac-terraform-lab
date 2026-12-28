# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and this project adheres to
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-12-28

### Added

- Parse `terraform show -json` plans into planned resources, dropping no-ops and skipping
  destroy-only resources.
- A policy engine with four check kinds (require attributes, forbidden values, required tags, denied
  CIDRs with nested search) and an fnmatch type match; a built-in default policy and a YAML override.
- Findings as text, JSON, CSV, Markdown or a standalone HTML dashboard.
- `analyze --fail-on` gate with exit codes for CI.
- Reproducible measurement (`tfaudit measure`) and `docs/results`.
- A self-contained lab (Terraform + local provider -> plan -> show -json -> audit) and Docker image.
