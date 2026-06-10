$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$Venv = Join-Path $Root ".venv-autonomy-win"
$Python = Join-Path $Venv "Scripts\python.exe"

if (!(Test-Path $Python)) {
    python -m venv $Venv
}

& $Python -m pip install -r (Join-Path $Root "pc_host\requirements.txt")
& $Python (Join-Path $Root "pc_host\apps\face_tracking_demo.py") `
    --config (Join-Path $Root "pc_host\config\autonomy\face_tracking.example.json") `
    @args
