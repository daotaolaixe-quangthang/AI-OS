$certFile = "$env:USERPROFILE\.mitmproxy\mitmproxy-ca-cert.cer"
$certPem  = "$env:USERPROFILE\.mitmproxy\mitmproxy-ca-cert.pem"

Write-Host ""
Write-Host "=== [1] Cert Files on Disk ===" -ForegroundColor Cyan
if (Test-Path $certFile) {
    Write-Host "  [OK]   .cer found : $certFile" -ForegroundColor Green
} else {
    Write-Host "  [MISS] .cer NOT found : $certFile" -ForegroundColor Red
}
if (Test-Path $certPem) {
    Write-Host "  [OK]   .pem found : $certPem" -ForegroundColor Green
} else {
    Write-Host "  [MISS] .pem NOT found : $certPem" -ForegroundColor Red
}

Write-Host ""
Write-Host "=== [2] Windows Root Certificate Store ===" -ForegroundColor Cyan
$storeOutput = certutil -store Root 2>&1
$match = $storeOutput | Select-String -Pattern "mitmproxy" -CaseSensitive:$false
if ($match) {
    Write-Host "  [OK] mitmproxy cert IS trusted by Windows" -ForegroundColor Green
    $match | ForEach-Object { Write-Host "       $_" -ForegroundColor DarkGreen }
} else {
    Write-Host "  [FAIL] mitmproxy cert NOT in Windows Root store" -ForegroundColor Red
    Write-Host "         Fix: Run CMD as Admin, then:" -ForegroundColor Yellow
    Write-Host "           certutil -addstore Root `"$certFile`"" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "=== [3] SSL Environment Variables (current session) ===" -ForegroundColor Cyan
Write-Host "  SSL_CERT_FILE      = $(if ($env:SSL_CERT_FILE)      { $env:SSL_CERT_FILE }      else { '[not set]' })"
Write-Host "  REQUESTS_CA_BUNDLE = $(if ($env:REQUESTS_CA_BUNDLE) { $env:REQUESTS_CA_BUNDLE } else { '[not set]' })"
Write-Host "  HTTPS_PROXY        = $(if ($env:HTTPS_PROXY)        { $env:HTTPS_PROXY }        else { '[not set]' })"
Write-Host "  HTTP_PROXY         = $(if ($env:HTTP_PROXY)         { $env:HTTP_PROXY }         else { '[not set]' })"

Write-Host ""
Write-Host "=== [4] Proxy Registry State ===" -ForegroundColor Cyan
$regPath = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Internet Settings"
$proxyEnable = (Get-ItemProperty -Path $regPath -Name ProxyEnable -ErrorAction SilentlyContinue).ProxyEnable
$proxyServer = (Get-ItemProperty -Path $regPath -Name ProxyServer -ErrorAction SilentlyContinue).ProxyServer
Write-Host "  ProxyEnable = $proxyEnable  (0=OFF, 1=ON)"
Write-Host "  ProxyServer = $proxyServer"

Write-Host ""
Write-Host "=== [5] Recommendation ===" -ForegroundColor Cyan
$certOk    = (Test-Path $certFile)
$storeOk   = ($match -ne $null)
$proxyOn   = ($proxyEnable -eq 1)
$sslEnvSet = ($env:SSL_CERT_FILE -ne $null -and $env:SSL_CERT_FILE -ne "")

if (-not $certOk) {
    Write-Host "  ACTION: Run mitmproxy/mitmdump once to generate cert files" -ForegroundColor Red
} elseif (-not $storeOk) {
    Write-Host "  ACTION: Install cert as Admin:" -ForegroundColor Red
    Write-Host "          certutil -addstore Root `"$certFile`"" -ForegroundColor Yellow
} elseif (-not $sslEnvSet) {
    Write-Host "  ACTION: SSL_CERT_FILE not set in this session." -ForegroundColor Yellow
    Write-Host "          If your target app uses Python/requests or bundled SSL," -ForegroundColor Yellow
    Write-Host "          launch it FROM the start_capture.bat window (not by double-click)." -ForegroundColor Yellow
} else {
    Write-Host "  All checks passed. If app still fails, it may use SSL pinning." -ForegroundColor Green
}
Write-Host ""
