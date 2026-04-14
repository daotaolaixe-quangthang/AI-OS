# Workflow 05 — Cleanup
# mitmproxy-traffic-capture

> **MANDATORY after every session** — even if capture failed or was interrupted.

---

## Windows Cleanup

```powershell
# Stop all mitmproxy processes
taskkill /F /IM mitmdump.exe 2>$null
taskkill /F /IM mitmproxy.exe 2>$null
taskkill /F /IM mitmweb.exe 2>$null

# Disable system proxy
$r = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Internet Settings"
Set-ItemProperty $r ProxyEnable 0

# Clear proxy env vars
Remove-Item Env:HTTPS_PROXY -ErrorAction SilentlyContinue
Remove-Item Env:HTTP_PROXY  -ErrorAction SilentlyContinue
Remove-Item Env:REQUESTS_CA_BUNDLE -ErrorAction SilentlyContinue
Remove-Item Env:SSL_CERT_FILE -ErrorAction SilentlyContinue

# Verify
$state = (Get-ItemProperty $r).ProxyEnable
Write-Host "Proxy: $(if($state -eq 0){'OFF ✅'}else{'STILL ON ⚠️ — run manually'})" `
    -ForegroundColor $(if($state -eq 0){'Green'}else{'Red'})

# Internet test
$ok = (Invoke-WebRequest "https://google.com" -UseBasicParsing -TimeoutSec 5 -ErrorAction SilentlyContinue).StatusCode -eq 200
Write-Host "Internet: $(if($ok){'OK ✅'}else{'FAIL ❌ — check proxy settings'})"
```

---

## Linux Cleanup

```bash
# Stop mitmproxy
kill $(pgrep mitmdump) 2>/dev/null
kill $(pgrep mitmproxy) 2>/dev/null

# Clear proxy env
unset http_proxy https_proxy HTTP_PROXY HTTPS_PROXY
unset REQUESTS_CA_BUNDLE SSL_CERT_FILE

# Verify
echo "http_proxy='$http_proxy'"   # Should be empty
curl -s --max-time 5 https://google.com -o /dev/null && echo "Internet OK ✅" || echo "Internet FAIL ❌"
```

---

## Transparent Mode Cleanup (Linux only)

If you ran Method Transparent in workflow 02:

```bash
sudo iptables -t nat -D OUTPUT -p tcp --dport 80  -j REDIRECT --to-port 8080
sudo iptables -t nat -D OUTPUT -p tcp --dport 443 -j REDIRECT --to-port 8080
echo "[OFF] iptables rules cleared"

# Verify
sudo iptables -t nat -L OUTPUT
# Should show no mitmproxy REDIRECT rules
```

---

## Emergency Cleanup Script (proxy stuck ON)

```powershell
# Windows — if Ctrl+C was used and proxy is stuck
$SKILL = "AI-OS\skills\mitmproxy-traffic-capture\scripts"
powershell -ExecutionPolicy Bypass -File "$SKILL\_cleanup.ps1"

# Or toggle manually
& "$SKILL\toggle_proxy.bat"
```

---

## Cleanup Checklist

- [ ] `mitmdump.exe` / `mitmdump` process stopped
- [ ] System proxy disabled (ProxyEnable = 0 / env vars unset)
- [ ] Internet working (curl/browser test passes)
- [ ] Capture files saved in `captures/`
- [ ] Analysis report generated (if needed)
- [ ] Context file updated with new findings (if applicable)
