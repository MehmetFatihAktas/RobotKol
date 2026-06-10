Set-StrictMode -Version Latest
$ErrorActionPreference = "Continue"

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$repo = Split-Path -Parent $scriptDir
Set-Location $repo

Write-Host "RobotKOL easy manual control"
Write-Host "Port: COM5"
Write-Host "NEMA speed: easy/slow"
Write-Host "Servo 1: enabled, slow"
Write-Host "Servo 2: disabled"
Write-Host "Back/Select: J2-J3 angle limit override on/off"
Write-Host "Normal mode: J3 protected, slow"
Write-Host ""

try {
  & (Join-Path $scriptDir "run_manual_xbox_win.ps1") COM5
}
catch {
  Write-Host ""
  Write-Host "Bridge error:"
  Write-Host $_
}
finally {
  Write-Host ""
  Write-Host "Bridge stopped. Press Enter to close this window."
  Read-Host | Out-Null
}
