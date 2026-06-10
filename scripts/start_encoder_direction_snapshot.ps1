Set-StrictMode -Version Latest
$ErrorActionPreference = "Continue"

$repo = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $repo

Write-Host "RobotKOL manual encoder direction snapshot"
Write-Host "Port: COM5"
Write-Host "Mode: motors disabled, hand-move joints, one-shot encoder reads"
Write-Host ""
Write-Host "Use this to learn what happens when J2/J3/J4 are bent toward the user."
Write-Host ""

try {
  python pc_host\manual_encoder_direction_snapshot_win.py --port COM5
}
catch {
  Write-Host ""
  Write-Host "Snapshot error:"
  Write-Host $_
}
finally {
  Write-Host ""
  Write-Host "Snapshot tool stopped. Press Enter to close this window."
  Read-Host | Out-Null
}
