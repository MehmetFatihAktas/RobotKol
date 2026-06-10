$ErrorActionPreference = "Stop"

# scripts/  -> RobotKOL/ (parent)
$Root   = Split-Path -Parent $PSScriptRoot
$PCHost = Join-Path $Root "pc_host"
$Venv   = Join-Path $Root ".venv-dashboard-win"
$Python = Join-Path $Venv "Scripts\python.exe"

if (!(Test-Path $Python)) {
    python -m venv $Venv
}

$ReqFile = Join-Path $PCHost "requirements.txt"
if (Test-Path $ReqFile) {
    & $Python -m pip install --quiet -r $ReqFile
}

& $Python (Join-Path $PCHost "apps\safety_dashboard.py") @args
