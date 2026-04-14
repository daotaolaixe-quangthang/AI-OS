$reg = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Internet Settings"

# Disable proxy
Set-ItemProperty -Path $reg -Name ProxyEnable -Value 0
Write-Host "[OK] ProxyEnable set to 0 (OFF)"

# Kill leftover mitmproxy processes
foreach ($name in @("mitmdump", "mitmproxy", "mitmweb")) {
    $p = Get-Process -Name $name -ErrorAction SilentlyContinue
    if ($p) {
        Stop-Process -Name $name -Force -ErrorAction SilentlyContinue
        Write-Host "[OK] Killed: $name"
    } else {
        Write-Host "[--] Not running: $name"
    }
}

# WinInet notify
try {
    Add-Type -TypeDefinition 'using System;using System.Runtime.InteropServices;public class WI2{[DllImport("wininet.dll")]public static extern bool InternetSetOption(IntPtr h,int o,IntPtr b,int l);}' -ErrorAction SilentlyContinue
    [WI2]::InternetSetOption([IntPtr]::Zero, 39, [IntPtr]::Zero, 0) | Out-Null
    [WI2]::InternetSetOption([IntPtr]::Zero, 37, [IntPtr]::Zero, 0) | Out-Null
    Write-Host "[OK] WinInet notified - browser proxy settings refreshed"
} catch {
    Write-Host "[WARN] WinInet notify failed - may need browser restart"
}

# Verify
$val = (Get-ItemProperty -Path $reg -Name ProxyEnable).ProxyEnable
if ($val -eq 0) {
    Write-Host ""
    Write-Host "[OK] Internet restored. ProxyEnable = 0"
} else {
    Write-Host "[FAIL] ProxyEnable still = $val"
}
