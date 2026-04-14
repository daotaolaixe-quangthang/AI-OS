# Safety Rules — mitmproxy-traffic-capture

## RULE S-01 — Token Redaction (MANDATORY)

Never expose full authentication tokens in output, logs, or reports.

**Format:**
```
Authorization: Bearer eyJhbGciO...[REDACTED]
```
Show first 30 chars only. Exception: user explicitly requests full token for JWT claims debugging.

When `Set-Cookie` appears in response headers:
- Mask full cookie value
- Show only key names: `session=***REDACTED***`

---

## RULE S-02 — Proxy Cleanup is Mandatory

Always run `workflows/05-cleanup.md` after every session — even if capture failed.

Proxy left enabled after session = broken internet for user.

**Emergency cleanup (Windows):**
```powershell
$r = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Internet Settings"
Set-ItemProperty $r ProxyEnable 0
taskkill /F /IM mitmdump.exe /IM mitmweb.exe 2>$null
Write-Host "[OK] Proxy cleared"
```

**Emergency cleanup (Linux):**
```bash
kill $(pgrep mitmdump) 2>/dev/null
unset http_proxy https_proxy HTTP_PROXY HTTPS_PROXY REQUESTS_CA_BUNDLE SSL_CERT_FILE
```

---

## RULE S-03 — Transparent Mode Requires Explicit Confirmation

Before running Mode 3 (iptables redirect):
1. Warn user that ALL TCP 80/443 traffic will be redirected
2. Confirm user understands this affects every app on the machine
3. Get explicit user confirmation before running any iptables command

---

## RULE S-04 — Capture Scope Must Be Declared

Before running capture:
- Ask or confirm `TARGET_DOMAINS` — which domains to capture
- Ask or confirm `SKIP_DOMAINS` — CDN, fonts, analytics to skip
- Default: `CAPTURE_ALL = False` — only capture declared domains

---

## RULE S-05 — Port Conflict Check Before Start

Check port 8080 before starting mitmproxy:

```powershell
# Windows
netstat -ano | findstr :8080
```
```bash
# Linux
lsof -i :8080
```

If busy → use port 8888 and update both proxy settings and mitmdump command.

---

## RULE S-06 — CA Certificate Must Be Verified Before Mode 1 HTTPS

On a new machine, verify cert is installed:

```powershell
# Windows
Get-ChildItem Cert:\LocalMachine\Root | Where-Object {$_.Subject -like "*mitmproxy*"}
```
```bash
# Linux
ls /usr/local/share/ca-certificates/mitmproxy.crt 2>/dev/null && echo "CERT OK" || echo "NOT INSTALLED"
```

If not installed → follow `workflows/01-environment-setup.md` cert section first.
