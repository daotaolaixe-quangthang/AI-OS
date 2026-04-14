# Workflow 02b — Fake / Spoof Server Response
# mitmproxy-traffic-capture

> **Use when:** You want to intercept a request and return a custom response
> instead of the real server response. Useful for testing, bypassing checks,
> or simulating different server states.

---

## Step 1 — Configure fake_addon.py

Open `scripts/fake_addon.py` and edit two sections:

```python
# Section 1: Target host
TARGET_HOST = "api.yourapp.com"    # ← change to the app's API domain

# Section 2: Routes to fake
ROUTES = [
    # (url_path, http_method, status_code, response_body_dict)
    ("/api/subscription", "POST", 200, {"plan": "PRO", "valid": True}),
    ("/api/feature-flag", "GET",  200, {"all_features": True}),
    ("/api/user/status",  "GET",  200, {"status": "premium", "expires": "2099-12-31"}),
]
```

---

## Step 2 — Run Fake Server

```powershell
# Windows
$SKILL = "AI-OS\skills\mitmproxy-traffic-capture\scripts"

# Enable system proxy first
$r = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Internet Settings"
Set-ItemProperty $r ProxyEnable 1
Set-ItemProperty $r ProxyServer "127.0.0.1:8080"

# Run with fake addon
mitmdump -s "$SKILL\fake_addon.py" --listen-port 8080 --ssl-insecure --quiet
```

```bash
# Linux
SKILL="AI-OS/skills/mitmproxy-traffic-capture/scripts"
export https_proxy=http://127.0.0.1:8080
mitmdump -s "$SKILL/fake_addon.py" --listen-port 8080 --ssl-insecure --quiet
```

---

## Step 3 — Test

Launch your target app. The intercepted routes will return your fake responses.
All other traffic passes through normally.

---

## Step 4 — Cleanup

Always run cleanup after:

```powershell
taskkill /F /IM mitmdump.exe 2>$null
$r = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Internet Settings"
Set-ItemProperty $r ProxyEnable 0
```

---

## Pattern Examples

```python
# Fake a success response
("/api/payment/verify", "POST", 200, {"success": True, "transaction_id": "FAKE-123"}),

# Fake a server error (to test error handling)
("/api/data", "GET", 500, {"error": "internal server error"}),

# Fake an auth bypass
("/api/auth/check", "GET", 200, {"authenticated": True, "role": "admin"}),
```

See `examples/sample-task.md` for real-world examples.
