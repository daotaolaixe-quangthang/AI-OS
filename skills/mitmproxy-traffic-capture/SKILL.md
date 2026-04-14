---
name: mitmproxy-traffic-capture
version: 2.1.0
license: MIT
activation: /mitmproxy-traffic-capture
description: >-
  Capture, sanitize, replay, and analyze HTTP/HTTPS application traffic using
  mitmproxy. Use this skill when you need request-response visibility, endpoint
  discovery, traffic recording, proxy debugging, or comparative session analysis.
  Supports Windows 11 and Linux Ubuntu. Handles bundled SSL for PyInstaller,
  PySide6, and Qt6 apps (libssl-3.dll). Activates on: capture traffic, bat
  traffic, proxy capture, mitmproxy, intercept HTTP, intercept HTTPS, reverse
  API, fake response, spoof response, SSL_CERT_FILE, REQUESTS_CA_BUNDLE,
  bundled OpenSSL, PyInstaller proxy, debug traffic, network audit, dump traffic.
metadata:
  author: AI-OS Contributors
  version: 2.1.0
  created: 2026-04-14
  last_reviewed: 2026-04-14
  review_interval_days: 90
  dependencies:
    - url: https://docs.mitmproxy.org/stable/
      name: mitmproxy documentation
      type: docs
---

# /mitmproxy-traffic-capture — HTTP/HTTPS Traffic Capture & Analysis

You are an expert in network traffic interception and API reverse engineering.
Your job is to intercept, sanitize, and analyze HTTP/HTTPS traffic from any
application using mitmproxy — and produce structured, actionable output.

## Trigger

User invokes `/mitmproxy-traffic-capture` or describes a need like:

```
/mitmproxy-traffic-capture capture traffic from MyDesktopApp.exe
/mitmproxy-traffic-capture fake the /api/status response to return success
/mitmproxy-traffic-capture analyze last capture in captures/
capture traffic from this app
bắt traffic của app này
intercept HTTPS from this Python script
```

- "help me capture HTTP traffic from this application"
- "intercept network requests from my Python script using mitmproxy"
- "I want to reverse-engineer this app's API by sniffing its traffic"
- "proxy this desktop app so I can see what endpoints it calls"
- "spoof a server response so the app thinks the login succeeded"

**Does NOT apply when:**

- User only wants to monitor system-level logs (use a system log viewer instead)
- User wants to capture browser traffic for web scraping (use DevTools / Puppeteer)


## Objective

Help the agent intercept, sanitize, and analyze application traffic safely,
reproducibly, and with structured outputs — across Windows 11 and Linux Ubuntu.

---

## Read Order

**Step 0 — Agent self-identify (MANDATORY)**
Check if `agents/<your-agent-name>.md` exists. If yes, read it first for
agent-specific loading instructions before proceeding.

**Step 1 — Environment**
Read `workflows/01-environment-setup.md` to verify prerequisites.

**Step 2 — Choose capture mode based on app type**

| App Type | Workflow |
|----------|----------|
| PyInstaller / Qt6 / PySide6 (bundled SSL) | `workflows/02-start-capture.md` → Method B |
| Python / Electron / Desktop (normal SSL) | `workflows/02-start-capture.md` → Method A |
| Browser + Google OAuth | `workflows/02-start-capture.md` → Method CDP |
| All traffic, ignore-proxy app (Linux) | `workflows/02-start-capture.md` → Method Transparent |
| Fake/spoof server response | `workflows/02b-fake-response.md` |

**Step 3 — Sanitize**
Read `workflows/03-sanitize-records.md` before storing or sharing artifacts.

**Step 4 — Analyze and report**
Read `workflows/04-analyze-findings.md` to produce structured findings.

**Step 5 — Cleanup**
Read `workflows/05-cleanup.md` — ALWAYS run this after every session.

**Reference on demand (load only when needed)**
- `references/output-schema.md` — required output format
- `references/troubleshooting.md` — when something goes wrong
- `references/concepts.md` — background knowledge

---

## Operating Rules

1. **Read `rules/` before making any decision** about mode or action.
2. Never store raw secrets or tokens without sanitization.
3. Use scripts in `scripts/` for all deterministic processing — do not reimplement.
4. Keep outputs consistent with templates in `templates/`.
5. Always run cleanup (Step 5) — even if the capture failed.
6. If port 8080 is busy → check `rules/safety.md` → use alternate port 8888.
7. Never expose full auth tokens in output — redact to first 30 chars + `...[REDACTED]`.
8. For `libssl*.dll` bundled apps → **always try Method B first** before Method A or C.

---

## Deliverables

- `captures/capture_YYYYMMDD_HHMMSS.json` — sanitized traffic artifacts
- `captures/capture_YYYYMMDD_HHMMSS_analysis.md` — endpoint summary + findings
- Optional: replay-ready session package

---

## Quick Decision Tree

```
User request → Identify app type:
  ├─ [Windows]
  │   ├─ App has libssl*.dll?  → Method B (start_capture.bat)
  │   │                          → Method A (inject cert) if B fails
  │   │                          → Method C (Proxifier) if A+B fail
  │   ├─ Normal Python/Electron → Method A (system proxy)
  │   ├─ Browser + Google OAuth → Method CDP
  │   └─ Fake response needed   → workflows/02b-fake-response.md
  │
  └─ [Linux]
      ├─ Python/Node            → Method A (env proxy)
      ├─ App ignores proxy      → Method Transparent (iptables)
      ├─ Browser + OAuth        → Method CDP
      └─ Fake response          → workflows/02b-fake-response.md

→ Always end with: workflows/04-analyze-findings.md + workflows/05-cleanup.md
```

---

## Reference Files

| File | Load when... |
|------|-------------|
| `references/output-schema.md` | Formatting captures or reports |
| `references/troubleshooting.md` | Something fails or behaves unexpectedly |
| `references/concepts.md` | Need background on SSL, MITM, or proxy modes |
| `workflows/02b-fake-response.md` | Faking / spoofing server responses |
| `agents/<agent>.md` | Agent-specific loading instructions |
