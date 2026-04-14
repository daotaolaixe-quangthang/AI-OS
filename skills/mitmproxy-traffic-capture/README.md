# mitmproxy-traffic-capture

Modular AI skill for capturing, sanitizing, replaying, and analyzing HTTP/HTTPS
traffic using mitmproxy. Supports Windows 11 and Linux Ubuntu. Handles standard
apps and bundled-SSL apps (PyInstaller, PySide6, Qt6).

---

## Import This Skill

Point your AI agent or IDE tool directly to this folder:

```
AI-OS/skills/mitmproxy-traffic-capture
```

No other files from the repo root are required.

---

## Quick Import Guide

```
1. manifest.yaml   ← machine-readable metadata (start here for tooling)
2. SKILL.md        ← AI entrypoint (read order, rules, decision tree)
3. agents/         ← adapter for your specific agent
4. workflows/      ← step-by-step execution guides
5. references/     ← technical depth, schemas, troubleshooting
6. scripts/        ← deterministic execution scripts
```

---

## Use This Skill When

- Debugging apps with network visibility needs
- Recording request/response traffic for API documentation
- Reverse engineering proprietary APIs
- Building endpoint maps for automation
- Analyzing suspicious or failing sessions
- Intercepting and spoofing server responses for testing

---

## App Type → Capture Method

| App Type | Method | Notes |
|----------|--------|-------|
| PyInstaller / Qt6 / PySide6 | Method B (bat launcher) | Has bundled libssl*.dll |
| Python / Electron / Desktop | Method A (system proxy) | Standard SSL trust chain |
| Chrome / Firefox + Google OAuth | Method CDP | No proxy needed |
| Any app that ignores proxy (Linux) | Method Transparent | Requires root |

---

## Main Outputs

- `captures/capture_YYYYMMDD_HHMMSS.json` — sanitized traffic records
- `captures/capture_YYYYMMDD_HHMMSS_analysis.md` — endpoint summary and findings
- Optional replay-ready session package

---

## Version

See [manifest.yaml](manifest.yaml) for version and compatibility info.  
See [CHANGELOG.md](CHANGELOG.md) for change history.
