# Data Handling Rules — mitmproxy-traffic-capture

## Sensitive Data Classification

| Data Type | Handling Required |
|-----------|-----------------|
| Authorization Bearer tokens | Redact to first 30 chars + `...[REDACTED]` |
| API keys in query params | Redact fully: `?key=***REDACTED***` |
| Password fields in body | Redact fully: `"password": "***REDACTED***"` |
| Session cookies | Show key names only, mask values |
| Refresh tokens | Redact fully |
| PII (email, phone, name) | Keep for analysis, note in report |
| Internal IPs/hostnames | Preserve — useful for endpoint mapping |

---

## Sanitize Before Storing

Always run `scripts/sanitize_records.py` before saving final capture artifacts:
```powershell
python scripts\sanitize_records.py captures\capture_YYYYMMDD.json
```

---

## Capture Scope

Never capture beyond declared `TARGET_DOMAINS`.
If `CAPTURE_ALL = True` — document explicitly in session README:
```markdown
## Session Scope
- CAPTURE_ALL: true
- Reason: full audit requested by user
- Date: 2026-04-14
```

---

## Retention

Capture files should not be committed to git by default.
Add `captures/*.json` to `.gitignore`.
Only `.md` analysis reports may be committed if they are properly sanitized.
