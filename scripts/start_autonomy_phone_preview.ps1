Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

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

Write-Host "RobotKOL phone autonomy PREVIEW"
Write-Host "Camera: $CameraUrl"
Write-Host "Teensy: disabled"
Write-Host "Close: q or ESC in video window"
Write-Host ""

& (Join-Path $scriptDir "run_face_tracking_win.ps1") `
  --config (Join-Path $repo "pc_host\config\autonomy\phone_ip_teensy.example.json") `
  --camera-url $CameraUrl `
  --opencv-backend ffmpeg
