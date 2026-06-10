Set-StrictMode -Version Latest
$ErrorActionPreference = "Continue"

$repo = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $repo

Write-Host "RobotKOL joint direction probe"
Write-Host "Port: COM5"
Write-Host "Mode: tiny automatic +/- jogs, no Xbox"
Write-Host "Servo 2: disabled / not used"
Write-Host ""
Write-Host "Watch each movement and type the physical direction you saw."
Write-Host "Use q inside the script to stop safely."
Write-Host ""

try {
  python pc_host\joint_direction_probe_win.py --port COM5
}
catch {
  Write-Host ""
  Write-Host "Probe error:"
  Write-Host $_
}
finally {
  Write-Host ""
  Write-Host "Probe stopped. Press Enter to close this window."
  Read-Host | Out-Null
}
