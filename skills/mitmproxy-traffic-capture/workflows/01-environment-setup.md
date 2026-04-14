# Workflow 01 — Environment Setup
# mitmproxy-traffic-capture

> **Run this once per machine.** Skip if mitmproxy is already installed and CA cert is in place.

---

## Step 1 — Verify Prerequisites

```powershell
# Windows
python --version        # Need 3.9+
pip show mitmproxy      # Need 10.0+
mitmdump --version      # Should output version string

# Check port availability
netstat -ano | findstr :8080
# No output = port free ✅
```

```bash
# Linux
python3 --version
pip3 show mitmproxy
mitmdump --version
lsof -i :8080
```

If mitmproxy not installed:
```bash
pip install mitmproxy
```

---

## Step 2 — Generate CA Certificate

```powershell
# Windows — run once to generate cert files
mitmdump --listen-port 8080
# Wait for "Proxy server listening at http://*:8080"
# Then press Ctrl+C immediately
# Cert generated at: %USERPROFILE%\.mitmproxy\
```

Verify cert files exist:
```powershell
Get-ChildItem "$env:USERPROFILE\.mitmproxy\"
# Should see: mitmproxy-ca-cert.pem, mitmproxy-ca-cert.p12, mitmproxy-ca.pem
```

---

## Step 3 — Install CA Certificate (Windows)

**Option A — P12 (recommended, Admin PowerShell required):**
```powershell
$cert = "$env:USERPROFILE\.mitmproxy\mitmproxy-ca-cert.p12"
Import-PfxCertificate -FilePath $cert `
    -CertStoreLocation Cert:\LocalMachine\Root `
    -Password (New-Object System.Security.SecureString)
Write-Host "[OK] CA Certificate installed in Trusted Root"
```

**Option B — via browser (no Admin needed):**
1. Open Chrome/Edge → Settings → Privacy → Security → Manage certificates
2. Trusted Root Certification Authorities → Import
3. Select `%USERPROFILE%\.mitmproxy\mitmproxy-ca-cert.pem`

**Verify:**
```powershell
Get-ChildItem Cert:\LocalMachine\Root | Where-Object {$_.Subject -like "*mitmproxy*"}
# Should show mitmproxy entry ✅
```

---

## Step 3 — Install CA Certificate (Linux)

```bash
# Generate cert first (same as Windows Step 2)
mitmdump --listen-port 8080 &
sleep 2; kill %1

# Install cert
sudo cp ~/.mitmproxy/mitmproxy-ca-cert.pem /usr/local/share/ca-certificates/mitmproxy.crt
sudo update-ca-certificates

# Verify
ls /usr/local/share/ca-certificates/mitmproxy.crt && echo "[OK] cert installed"
```

---

## Step 4 — Verify Setup

```powershell
# Windows — quick functional test
$r = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Internet Settings"
Set-ItemProperty $r ProxyEnable 1
Set-ItemProperty $r ProxyServer "127.0.0.1:8080"

# Start mitmdump in background
Start-Process -NoNewWindow mitmdump -ArgumentList "--listen-port 8080 --quiet"
Start-Sleep 2

# Test HTTPS through proxy
$result = Invoke-WebRequest "https://httpbin.org/get" -UseBasicParsing
Write-Host "Status: $($result.StatusCode)"  # Should be 200

# Cleanup
$r = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Internet Settings"
Set-ItemProperty $r ProxyEnable 0
taskkill /F /IM mitmdump.exe 2>$null
```

✅ Setup complete when HTTPS test returns 200.

---

## Checklist

- [ ] Python 3.9+ installed
- [ ] mitmproxy 10.0+ installed
- [ ] CA cert generated at `~/.mitmproxy/`
- [ ] CA cert installed in system trust store
- [ ] Port 8080 available (or alternate port chosen)
- [ ] HTTPS test through proxy succeeds
