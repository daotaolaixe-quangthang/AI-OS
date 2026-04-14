# Operational Boundaries — mitmproxy-traffic-capture

## RULE B-01 — Platform Must Be Identified First

Agent MUST identify platform before suggesting any command.

| Platform | Proxy command style | Cert path |
|----------|--------------------|-----------| 
| Windows 11 | PowerShell registry | `%USERPROFILE%\.mitmproxy\` |
| Linux Ubuntu | export env vars | `~/.mitmproxy/` |

Never provide a Windows command on Linux or vice versa.

---

## RULE B-02 — App Type Determines Capture Mode

| App Type | Mode | Priority |
|----------|------|----------|
| PyInstaller + PySide6/Qt6 (libssl-3.dll) | Method B (bat) → A (inject) → C (Proxifier) | Try in order |
| Python requests/httpx | Method A (system proxy) | First choice |
| Python + Google OAuth | Method CDP | Avoids OAuth block |
| Electron / Node.js | Method A (system proxy) | First choice |
| Java / JVM | Method A + `-Dhttps.proxyHost` | First choice |
| .NET app | Method A (WinInet) | First choice |
| Go binary | Method C (Proxifier/Transparent) | Cannot set proxy via env |
| Chrome/Firefox | Method CDP (if OAuth) else Method A | Depends on OAuth need |
| Docker container | Method A (bridge) or host proxy | Depends on network mode |
| Android emulator | Method A (adb proxy) | First choice |

---

## RULE B-03 — Scripts Are Authoritative

Do not rewrite or paraphrase script logic inline.
Use scripts from `scripts/` as-is.
If a script needs to be modified: document the change, don't silently alter behavior.

---

## RULE B-04 — Output Goes to Project Root, Not Skill Folder

Capture output always goes to the **project being analyzed**:
```
<project_root>/captures/capture_YYYYMMDD_HHMMSS.json
```

**Never** write output inside the skill folder itself.

---

## RULE B-05 — Detect Bundled SSL Before Choosing Mode

If app directory contains `libssl*.dll` or `libssl.so`:
- App uses its own OpenSSL — system cert store is ignored
- Method B (SSL_CERT_FILE env var) must be tried first
- Method A (inject into cacert.pem) if B fails
- Method C (Proxifier / transparent) if A+B fail

Detection:
```powershell
Get-ChildItem "app_dir" -Recurse -Filter "libssl*.dll"
# If any result → bundled SSL → use Method B
```
