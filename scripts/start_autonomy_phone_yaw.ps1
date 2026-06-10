Set-StrictMode -Version Latest
$ErrorActionPreference = "Continue"

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$repo = Split-Path -Parent $scriptDir
Set-Location $repo

$CameraUrl = $args[0]
if (-not $CameraUrl) {
  $CameraUrl = Read-Host "Telefon IP kamera video URL"
}
if (-not $CameraUrl) {
  throw "Telefon IP kamera URL bos olamaz. Ornek: http://192.168.43.1:8080/video"
}

try {
  Invoke-WebRequest -UseBasicParsing -Method Post -ContentType 'application/json' -Body '{}' http://127.0.0.1:8790/api/disconnect -TimeoutSec 2 | Out-Null
} catch { }

$targets = @()
foreach ($proc in Get-CimInstance Win32_Process | Where-Object { $_.Name -match '^python' }) {
  $cmd = $proc.CommandLine -as [string]
  if ($cmd -like '*manual_xbox_bridge_win*' -or $cmd -like '*manual_xbox.py*' -or $cmd -like '*manual_xbox_jog_win*') {
    $targets += $proc
  }
}
foreach ($p in $targets) {
  Stop-Process -Id $p.ProcessId -Force -ErrorAction SilentlyContinue
}

Write-Host "RobotKOL phone autonomy YAW-ONLY"
Write-Host "Camera: $CameraUrl"
Write-Host "Teensy: enabled, yaw_only"
Write-Host "Safety: J2/J3 not driven in this mode"
Write-Host "Emergency: close this window or press q/ESC in video window"
Write-Host ""

& (Join-Path $scriptDir "run_face_tracking_win.ps1") `
  --config (Join-Path $repo "pc_host\config\autonomy\phone_ip_teensy.example.json") `
  --camera-url $CameraUrl `
  --opencv-backend ffmpeg `
  --enable-teensy `
  --teensy-mode yaw_only
