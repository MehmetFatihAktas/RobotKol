$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$Url = "http://127.0.0.1:8790"

Write-Host "RobotKOL Safety Dashboard"
Write-Host "URL: $Url"
Start-Process powershell.exe -WindowStyle Hidden -ArgumentList @(
    "-NoProfile",
    "-Command",
    "Start-Sleep -Seconds 2; Start-Process '$Url'"
)

& (Join-Path $Root "scripts\run_safety_dashboard_win.ps1")

Read-Host "Dashboard kapandi. Cikmak icin Enter"
