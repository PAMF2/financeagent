$ErrorActionPreference = "Stop"
$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $repoRoot
$env:PYTHONPATH = $repoRoot

$port = $env:PORT
if (-not $port) { $port = "8080" }

uvicorn webhook.main:app --host 0.0.0.0 --port $port
