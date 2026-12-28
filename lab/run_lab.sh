#!/usr/bin/env bash
# Inside the lab: produce a Terraform plan, export it as JSON, audit it, and assert the expected finding.
set -euo pipefail

RUN="${RUN:-run1}"
OUT="/out/${RUN}"
mkdir -p "$OUT"

echo "== terraform plan =="
terraform -chdir=/lab/tf plan -input=false -lock=false -out=/tmp/plan.bin

echo "== export the plan as JSON =="
terraform -chdir=/lab/tf show -json /tmp/plan.bin > "$OUT/plan.json"

echo "== audit the plan =="
tfaudit analyze "$OUT/plan.json" -f json -o "$OUT/report.json" --fail-on none
tfaudit analyze "$OUT/plan.json" --fail-on none || true

echo "== assert the world-writable file is flagged and the safe one is not =="
python3 - "$OUT/report.json" <<'PY'
import json, sys
findings = json.load(open(sys.argv[1]))["findings"]
flagged = {(f["address"], f["rule_id"]) for f in findings}
assert ("local_file.world", "file-no-world-write") in flagged, flagged
assert not any(a == "local_file.good" for a, _ in flagged), flagged
print("audit ok:", sorted(flagged))
PY
echo "== wrote $OUT =="
