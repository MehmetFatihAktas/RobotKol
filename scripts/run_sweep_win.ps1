param(
    [string]$Port = "",
    [string]$Joints = "1,2,3,4",
    [double]$Amp = 20.0,
    [double]$Speed = 25.0,
    [double]$Accel = 50.0,
    [double]$Dwell = 2.5
)

$ErrorActionPreference = "Stop"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$RepoRoot = Split-Path -Parent $ScriptDir
$VenvDir = Join-Path $RepoRoot ".venv-manual-win"

if (-not (Test-Path $VenvDir)) {
    & (Join-Path $ScriptDir "setup_manual_env_win.ps1")
}

$Python = Join-Path $VenvDir "Scripts\python.exe"

$pyArgs = @((Join-Path $ScriptDir "sweep_motors_win.py"), "--joints", $Joints, "--amp", $Amp, "--speed", $Speed, "--accel", $Accel, "--dwell", $Dwell)
if ($Port) { $pyArgs += "--port"; $pyArgs += $Port }

& $Python @pyArgs
