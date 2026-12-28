# End to end for the tfaudit image, from PowerShell (also runs under pwsh on Linux in CI).
# Read-only mount, stdout only.
param([string]$Image = "tfaudit")
$ErrorActionPreference = "Continue"

$ver = (docker run --rm $Image --version | Out-String).Trim()
if ($ver -ne "tfaudit 1.0.0") { throw "bad version: $ver" }

$tmp = Join-Path ([System.IO.Path]::GetTempPath()) "tfaudit-e2e"
if (Test-Path $tmp) { Remove-Item -Recurse -Force $tmp }
New-Item -ItemType Directory -Force -Path $tmp | Out-Null
$f = Join-Path $tmp "plan.json"
@'
{"resource_changes":[
  {"address":"aws_instance.bad","type":"aws_instance","name":"bad","change":{"actions":["create"],"after":{"tags":{"env":"p"}}}},
  {"address":"aws_security_group.open","type":"aws_security_group","name":"open","change":{"actions":["create"],"after":{"ingress_cidr_blocks":["0.0.0.0/0"],"tags":{"env":"p","owner":"t"}}}}
]}
'@ | Set-Content -Path $f

$out = docker run --rm -v "${f}:/data/plan.json:ro" $Image analyze /data/plan.json -f json --fail-on none | Out-String
if ($out -notmatch '"findings": 2') { throw "unexpected output: $out" }

docker run --rm -v "${f}:/data/plan.json:ro" $Image analyze /data/plan.json --fail-on high 2>&1 | Out-Null
if ($LASTEXITCODE -ne 1) { throw "expected exit 1 on high finding, got $LASTEXITCODE" }
docker run --rm $Image analyze /data/missing.json 2>&1 | Out-Null
if ($LASTEXITCODE -ne 2) { throw "expected exit 2 on missing file, got $LASTEXITCODE" }

Remove-Item -Recurse -Force $tmp
Write-Host "docker e2e ok"
exit 0
