# Troubleshooting — mitmproxy-traffic-capture

---

## T-01: SSL certificate verify failed

**Symptom:** App throws `SSL: CERTIFICATE_VERIFY_FAILED` or connection error.

**Cause matrix:**

| App Type | Root Cause | Fix |
|----------|-----------|-----|
| Standard Python | CA cert not in system store | Re-run workflow 01 Step 3 |
| PyInstaller/Qt6 | Bundled libssl ignores system cert | Use Method B (start_capture.bat) |
| Go binary | Embedded cert bundle | Use Proxifier (Method C) |

**Quick check:**
```powershell
# Is mitmproxy cert in Windows trust store?
Get-ChildItem Cert:\LocalMachine\Root | Where {$_.Subject -like "*mitmproxy*"}
# No result = cert not installed → run workflow 01
```

---

## T-02: No traffic captured (empty JSON)

**Symptom:** Capture runs, app launches, but JSON file is empty or has 0 requests.

**Checklist:**
1. Is system proxy actually enabled?
   ```powershell
   (Get-ItemProperty "HKCU:\Software\Microsoft\Windows\CurrentVersion\Internet Settings").ProxyEnable
   # Must be 1
   ```
2. Is app launched from the SAME terminal session (inherits env vars)?
3. Does app have its own proxy bypass list?
4. Is `TARGET_DOMAINS` set too narrowly? Try `CAPTURE_ALL = True`.
5. Is the app using a bundled SSL library? → Switch to Method B.

---

## T-03: Port 8080 already in use

**Symptom:** `mitmdump` fails with "address already in use".

```powershell
# Find what's using 8080
netstat -ano | findstr :8080
# Note the PID at end of line

# Check what process it is
Get-Process -Id <PID>

# Option 1: Kill it (if safe)
taskkill /F /PID <PID>

# Option 2: Use different port
$env:MITM_PORT = "8888"
mitmdump -s scripts\capture_addon.py --listen-port 8888 --ssl-insecure --quiet
# Also update proxy settings to use port 8888
Set-ItemProperty "HKCU:\...\Internet Settings" ProxyServer "127.0.0.1:8888"
```

---

## T-04: Internet not working after session

**Symptom:** Browser/apps cannot reach internet after stopping mitmproxy.

**Root cause:** Proxy was not cleaned up properly.

**Fix (Windows):**
```powershell
$r = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Internet Settings"
Set-ItemProperty $r ProxyEnable 0
taskkill /F /IM mitmdump.exe 2>$null

# Verify
(Get-ItemProperty $r).ProxyEnable  # Must be 0
```

**Fix (Linux):**
```bash
unset http_proxy https_proxy HTTP_PROXY HTTPS_PROXY
curl https://google.com  # Should work
```

---

## T-05: mitmproxy shows "ClientConnected" but no requests

**Symptom:** mitmproxy shows connection events but no HTTP request lines.

**Cause:** App is doing DNS-over-HTTPS or has proxy bypass for the domain.

**Fix:**
- Check app's proxy bypass settings
- Try transparent mode (Linux) or Proxifier (Windows)
- Check if app uses DoH: look for requests to `cloudflare-dns.com` or `8.8.8.8:443`

---

## T-06: start_capture.bat exits immediately

**Symptom:** Bat file opens and closes instantly.

**Fix:**
```powershell
# Run bat from PowerShell to see error output
cmd /c "AI-OS\skills\mitmproxy-traffic-capture\scripts\start_capture.bat"
```

Common causes:
- mitmdump not in PATH → `where mitmdump` to verify
- Python not in PATH → `where python` to verify
- Antivirus blocking bat execution → add exception

---

## T-07: PyInstaller app crashes when proxy is active

**Symptom:** App starts but immediately crashes or shows network error.

**Root cause:** App validates SSL using its bundled OpenSSL and rejects mitmproxy cert.

**Sequence to try:**
1. Method B → `start_capture.bat` with `SSL_CERT_FILE` env set
2. Method A-inject → append cert to `_internal\certifi\cacert.pem`
3. Method C → Proxifier TCP-level, bypasses SSL verification entirely
