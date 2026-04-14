# Workflow 02 — Start Capture
# mitmproxy-traffic-capture

> **Choose your method based on app type.** See `SKILL.md` decision tree or `rules/boundaries.md`.

---

## Pre-flight Checks

```powershell
# Windows — always run these first
netstat -ano | findstr :8080                     # Port free?
Get-ChildItem "$env:USERPROFILE\.mitmproxy\"     # Cert exists?
Get-ChildItem "Cert:\LocalMachine\Root" | Where {$_.Subject -like "*mitmproxy*"}  # Cert trusted?
```

---

## Method A — System Proxy (Windows, normal apps)

**For:** Python, Electron, Node.js, .NET, Java apps without bundled SSL.

```powershell
# Resolve skill scripts path dynamically from your AI-OS repo root
# Option 1: Set AIOS_ROOT env var to your AI-OS install folder (recommended)
$SKILL = Join-Path $env:AIOS_ROOT "skills\mitmproxy-traffic-capture\scripts"
# Option 2: Hardcode your local path as a fallback
# $SKILL = "E:\2WEBApp\AI-OS\skills\mitmproxy-traffic-capture\scripts"

# 1. Enable system proxy
$r = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Internet Settings"
Set-ItemProperty $r ProxyEnable 1
Set-ItemProperty $r ProxyServer "127.0.0.1:8080"
Set-ItemProperty $r ProxyOverride "localhost;127.0.0.1;<local>"

# 2. Set env vars for Python apps
$env:HTTPS_PROXY        = "http://127.0.0.1:8080"
$env:HTTP_PROXY         = "http://127.0.0.1:8080"
$env:REQUESTS_CA_BUNDLE = "$env:USERPROFILE\.mitmproxy\mitmproxy-ca-cert.pem"
$env:SSL_CERT_FILE      = "$env:USERPROFILE\.mitmproxy\mitmproxy-ca-cert.pem"

# 3. Start capture
mitmdump -s "$SKILL\capture_addon.py" --listen-port 8080 --ssl-insecure --quiet
# → "Proxy server listening at http://*:8080"
# → Launch target app in another terminal (inherits env from this terminal)
# → Use the app normally
# → Ctrl+C to stop → JSON saved to captures/ inside the skill folder
```

**Linux equivalent:**
```bash
# Run from your project root — captures/ will be created there
cd /path/to/your-project

SKILL="AI-OS/skills/mitmproxy-traffic-capture/scripts"
export http_proxy="http://127.0.0.1:8080"
export https_proxy="http://127.0.0.1:8080"
export REQUESTS_CA_BUNDLE=~/.mitmproxy/mitmproxy-ca-cert.pem
export SSL_CERT_FILE=~/.mitmproxy/mitmproxy-ca-cert.pem
mitmdump -s "$SKILL/capture_addon.py" --listen-port 8080 --ssl-insecure --quiet &
python3 your_app.py
kill $(pgrep mitmdump)
unset http_proxy https_proxy HTTP_PROXY HTTPS_PROXY
# → captures/ created at /path/to/your-project/captures/
# → Override: export MITM_CAPTURE_DIR=/custom/output/path
```

---

## Method B — Bat Launcher (Windows, PyInstaller/Qt6/PySide6 with bundled libssl)

**For:** Apps with `libssl-3.dll` or `libssl.dll` in their directory.

**Detect first:**
```powershell
Get-ChildItem "C:\path\to\your\app" -Recurse -Filter "libssl*.dll"
# If any result → use Method B
```

**Run:**
```powershell
$SKILL = "AI-OS\skills\mitmproxy-traffic-capture\scripts"
& "$SKILL\start_capture.bat"
```

**What the bat does:**
1. Enables system proxy
2. Sets `SSL_CERT_FILE` + `REQUESTS_CA_BUNDLE` env
3. Starts mitmproxy (choose: mitmdump / mitmweb / mitmproxy TUI)
4. Waits 7 seconds for mitmproxy to be ready
5. Launches your app with all env vars inherited
6. Press ENTER (not Ctrl+C) to stop + cleanup

**If Method B fails → try Method A-inject:**
```powershell
# Find cert bundle in app
Get-ChildItem "app_dir" -Recurse -Include "*.pem","cacert*","ca-bundle*" | Select FullName

# Append mitmproxy CA to app's cert bundle
$bundle = "app_dir\_internal\certifi\cacert.pem"
Copy-Item $bundle "$bundle.bak"
Get-Content "$env:USERPROFILE\.mitmproxy\mitmproxy-ca-cert.pem" | Add-Content $bundle
Write-Host "[OK] cert appended"

# Then run start_capture.bat as usual
& "$SKILL\start_capture.bat"

# Restore after session
Copy-Item "$bundle.bak" $bundle; Remove-Item "$bundle.bak"
```

**If A-inject also fails → Method C (Proxifier):**
```
1. Install Proxifier (proxifier.com, 31-day trial)
2. Profile → Proxies → Add: 127.0.0.1:8080 HTTPS
3. Profile → Rules → Add: YourApp.exe → Proxy 127.0.0.1:8080
4. Run mitmdump normally (no system proxy needed)
5. Launch app normally (Proxifier routes TCP-level)
```

---

## Method CDP — Browser Capture (Chrome, OAuth-safe)

**For:** Chrome/Firefox with Google OAuth (proxy breaks OAuth).

```powershell
$SKILL = "AI-OS\skills\mitmproxy-traffic-capture\scripts"
python "$SKILL\cdp_capture.py"

# Options:
python "$SKILL\cdp_capture.py" --url https://yourapp.com --all
python "$SKILL\cdp_capture.py" --domains api.example.com cdn.example.com
```

```bash
# Linux
SKILL="AI-OS/skills/mitmproxy-traffic-capture/scripts"
python3 "$SKILL/cdp_capture.py" --url https://yourapp.com --all
```

Chrome opens automatically → use app normally → Ctrl+C to stop and save.

---

## Method Transparent — Iptables (Linux, apps that ignore proxy env)

> ⚠️ **Requires root. Routes ALL TCP 80/443 through mitmproxy.**  
> Confirm with user BEFORE running.

```bash
SKILL="AI-OS/skills/mitmproxy-traffic-capture/scripts"

echo "⚠️  This will redirect ALL TCP 80/443 on this machine through mitmproxy."
echo "    Requires root. Press Enter to continue, Ctrl+C to cancel."
read

sudo mitmdump --mode transparent --listen-port 8080 --ssl-insecure \
    -s "$SKILL/capture_addon.py" &

sudo iptables -t nat -A OUTPUT -p tcp --dport 80  -j REDIRECT --to-port 8080
sudo iptables -t nat -A OUTPUT -p tcp --dport 443 -j REDIRECT --to-port 8080
echo "[ON] Transparent proxy active"

# → Run your target app here

# CLEANUP (mandatory)
sudo iptables -t nat -D OUTPUT -p tcp --dport 80  -j REDIRECT --to-port 8080
sudo iptables -t nat -D OUTPUT -p tcp --dport 443 -j REDIRECT --to-port 8080
sudo kill %1
echo "[OFF] Transparent proxy cleared"
```

---

## Success Indicators

- mitmproxy console shows live request flow
- JSON file appears in `captures/` after stopping
- No SSL errors in target app (for Method A/B)

→ **Next:** `workflows/03-sanitize-records.md` then `workflows/04-analyze-findings.md`
