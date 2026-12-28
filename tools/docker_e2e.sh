#!/usr/bin/env bash
# End to end for the tfaudit image: version, then audit a plan (read-only mount, stdout).
set -euo pipefail
IMG="${1:-tfaudit}"

test "$(docker run --rm "$IMG" --version)" = "tfaudit 1.0.0"

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
cat > "$tmp/plan.json" <<'JSON'
{"resource_changes":[
  {"address":"aws_instance.bad","type":"aws_instance","name":"bad","change":{"actions":["create"],"after":{"tags":{"env":"p"}}}},
  {"address":"aws_security_group.open","type":"aws_security_group","name":"open","change":{"actions":["create"],"after":{"ingress_cidr_blocks":["0.0.0.0/0"],"tags":{"env":"p","owner":"t"}}}}
]}
JSON

out="$(docker run --rm -v "$tmp/plan.json:/data/plan.json:ro" "$IMG" analyze /data/plan.json -f json --fail-on none)"
echo "$out" | grep -q '"findings": 2' || { echo "unexpected: $out"; exit 1; }

# a high finding fails the gate (exit 1); a missing file is a usage error (exit 2)
set +e
docker run --rm -v "$tmp/plan.json:/data/plan.json:ro" "$IMG" analyze /data/plan.json --fail-on high >/dev/null
test $? -eq 1 || { echo "expected exit 1 on high finding"; exit 1; }
docker run --rm "$IMG" analyze /data/missing.json >/dev/null 2>&1
test $? -eq 2 || { echo "expected exit 2 on missing file"; exit 1; }
set -e

echo "docker e2e ok"
