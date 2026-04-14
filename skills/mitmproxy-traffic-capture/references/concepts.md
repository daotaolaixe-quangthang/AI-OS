# Core Concepts — mitmproxy-traffic-capture

---

## What is mitmproxy?

mitmproxy is an open-source, interactive HTTPS proxy for traffic interception. It positions itself between an application and the internet, decrypting TLS traffic using a self-signed CA certificate that is trusted by the operating system.

**Three modes:**
- `mitmdump` — headless CLI, ideal for scripts and automation
- `mitmproxy` — interactive TUI with filtering
- `mitmweb` — web UI in browser

---

## How HTTPS Interception Works

```
App → [mitmproxy CA cert trusted] → mitmproxy → Real Server
         ↑
    mitmproxy decrypts here,
    reads plaintext request/response,
    re-encrypts toward real server
```

For this to work, the mitmproxy CA certificate must be:
1. Generated (`~/.mitmproxy/mitmproxy-ca-cert.pem`)
2. Trusted by the OS (Trusted Root store on Windows, update-ca-certificates on Linux)
3. NOT bypassed by the app's own cert bundle

---

## Bundled SSL Problem (PyInstaller / Qt6 / PySide6)

When Python apps are compiled with PyInstaller or use Qt6/PySide6, they often bundle their own `libssl-3.dll` / `libssl.so`. This means:

- The app uses **its own OpenSSL**, not the system's
- The app validates certificates against **its own cert bundle** (`certifi/cacert.pem` inside the bundle)
- **The system trust store is ignored**
- Even if mitmproxy CA is in Windows Trusted Root → the app still rejects it

**Solutions (in priority order):**
1. Set `SSL_CERT_FILE` env var → if app reads it → Method B
2. Inject mitmproxy CA into the app's `cacert.pem` → Method A
3. Use Proxifier (Windows) or iptables (Linux) for TCP-level interception → Method C

---

## CDP (Chrome DevTools Protocol) Mode

Instead of a proxy, the CDP mode uses the Chrome browser's built-in debugging protocol to observe network traffic. This approach:

- Does **not** require SSL certificate manipulation
- Does **not** intercept at the TCP level
- Captures only browser-originated requests
- Works with Google OAuth (no session breaking)

---

## Proxy Hierarchy

When traffic leaves an app, proxy settings are checked in this order (Windows):

1. App-specific proxy settings (e.g., `--proxy` flag)
2. Environment variables (`HTTPS_PROXY`, `http_proxy`)
3. WinInet system proxy (registry key `ProxyServer`)
4. No proxy (direct connection)

For Python `requests` library: env vars take priority over system proxy.
For Qt/PySide6 apps: depends on whether the app calls `QNetworkProxyFactory`.

---

## Capture JSON vs HAR

mitmproxy can output raw flows (binary), but our `capture_addon.py` converts to:
- **JSON** — custom schema (see `references/output-schema.md`) — recommended
- **HAR** — standard HTTP Archive format — compatible with browser dev tools

Use JSON for analysis with our scripts; use HAR for browser replay tools.
