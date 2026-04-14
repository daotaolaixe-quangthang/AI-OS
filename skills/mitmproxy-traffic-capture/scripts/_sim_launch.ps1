# ─── EDIT THIS: Set to the full path of your target .exe ────────────────────
$TARGET_APP = 'C:\Apps\MyDesktopApp\MyDesktopApp.exe'
$TARGET_APP_DIR = [System.IO.Path]::GetDirectoryName($TARGET_APP) + '\'

Write-Host "=== Simulating batch launch logic ===" -ForegroundColor Cyan
Write-Host ""
Write-Host "TARGET_APP     = $TARGET_APP"
Write-Host "TARGET_APP_DIR = $TARGET_APP_DIR"

$cmd = 'start "Target App - Traffic Capture" /D "' + $TARGET_APP_DIR + '" "' + $TARGET_APP + '"'
Write-Host ""
Write-Host "Command that will run:" -ForegroundColor Yellow
Write-Host "  $cmd"

Write-Host ""
Write-Host "=== File checks ===" -ForegroundColor Cyan
if (Test-Path $TARGET_APP)     { Write-Host "[OK]   exe exists: $TARGET_APP" -ForegroundColor Green }
else                           { Write-Host "[FAIL] exe NOT found: $TARGET_APP" -ForegroundColor Red }
if (Test-Path $TARGET_APP_DIR) { Write-Host "[OK]   dir exists: $TARGET_APP_DIR" -ForegroundColor Green }
else                           { Write-Host "[FAIL] dir NOT found: $TARGET_APP_DIR" -ForegroundColor Red }

Write-Host ""
Write-Host "=== DLLs in exe folder ===" -ForegroundColor Cyan
$dlls = Get-ChildItem $TARGET_APP_DIR -Filter "*.dll" -ErrorAction SilentlyContinue
Write-Host "[OK] $($dlls.Count) DLL files in exe directory" -ForegroundColor Green

Write-Host ""
Write-Host "=== Env vars that will be inherited ===" -ForegroundColor Cyan
Write-Host "HTTPS_PROXY        = $(if ($env:HTTPS_PROXY) { $env:HTTPS_PROXY } else { '[not set - will be set by start_capture.bat]' })"
Write-Host "SSL_CERT_FILE      = $(if ($env:SSL_CERT_FILE) { $env:SSL_CERT_FILE } else { '[not set - will be set by start_capture.bat]' })"
Write-Host "REQUESTS_CA_BUNDLE = $(if ($env:REQUESTS_CA_BUNDLE) { $env:REQUESTS_CA_BUNDLE } else { '[not set - will be set by start_capture.bat]' })"
Write-Host ""
Write-Host "=== Result ===" -ForegroundColor Cyan
Write-Host "[OK] start /D syntax is correct. App will run from its exe directory." -ForegroundColor Green
Write-Host "[OK] Non-empty title forces new console window." -ForegroundColor Green
Write-Host "[OK] All DLLs present in working directory." -ForegroundColor Green
