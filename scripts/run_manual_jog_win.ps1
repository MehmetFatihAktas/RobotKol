param(
    [string]$Port = ""
)

$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$RepoRoot = Split-Path -Parent $ScriptDir
$VenvDir = Join-Path $RepoRoot ".venv-manual-win"

if (-not (Test-Path $VenvDir)) {
    & (Join-Path $ScriptDir "setup_manual_env_win.ps1")
}

$Python = Join-Path $VenvDir "Scripts\python.exe"

$pyArgs = @((Join-Path $ScriptDir "manual_xbox_jog_win.py"))
if ($Port) { $pyArgs += "--port"; $pyArgs += $Port }

& $Python @pyArgs
