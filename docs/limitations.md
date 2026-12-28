# Limitations

- **Plan-time, not apply-time.** `tfaudit` sees planned attributes. Values still "known after apply"
  are absent from the plan and cannot be checked; re-audit the post-apply state if you need them.
- **Attribute-level rules, not full policy-as-code.** The four check kinds (require attributes,
  forbid values, require tags, deny CIDRs) cover common hygiene. Cross-resource invariants, counting,
  or arbitrary logic are out of scope — reach for OPA/Conftest or Sentinel when you need them.
- **CIDR matching is exact-string.** `denied_cidrs` matches listed CIDR strings verbatim; it does not
  do subnet containment (so `0.0.0.0/1` is not caught by a `0.0.0.0/0` rule).
- **Tags are read from `after.tags`.** Providers that expose tags under a different attribute need a
  rule written against that attribute.
- **Type match is glob, not semantic.** Rules match resource *type names* with fnmatch; a new provider
  with differently named types needs its own rules.
- **The lab uses the local provider.** It proves the `plan → show -json → audit` path end to end with
  no cloud credentials; it does not exercise any particular cloud provider's schema.
