# Workflow 03 — Sanitize Records
# mitmproxy-traffic-capture

> Run this before storing, sharing, or committing any capture artifacts.

---

## Step 1 — Run Sanitize Script

```powershell
# Windows
$SKILL = "AI-OS\skills\mitmproxy-traffic-capture\scripts"
$capture = ".\captures\capture_YYYYMMDD_HHMMSS.json"   # ← your capture file

python "$SKILL\sanitize_records.py" $capture
# Output: capture_YYYYMMDD_HHMMSS_sanitized.json
```

```bash
# Linux
SKILL="AI-OS/skills/mitmproxy-traffic-capture/scripts"
python3 "$SKILL/sanitize_records.py" captures/capture_YYYYMMDD_HHMMSS.json
```

---

## Step 2 — Verify Sanitization

Check the sanitized file manually for:
- [ ] No full Bearer tokens (should be `eyJ...[REDACTED]`)
- [ ] No plaintext passwords in request bodies
- [ ] Cookie values masked
- [ ] API keys in URL params replaced with `***REDACTED***`

---

## Step 3 — Replace Original If Needed

```powershell
# If sanitized version is final, rename:
$base = ".\captures\capture_YYYYMMDD_HHMMSS"
Move-Item "$base.json" "$base_raw.json.bak"
Move-Item "$base_sanitized.json" "$base.json"
```

---

## What sanitize_records.py Does

- Redacts `Authorization` headers to first 30 chars + `...[REDACTED]`
- Redacts `Cookie` / `Set-Cookie` header values
- Redacts `password`, `token`, `secret`, `api_key` fields in JSON bodies
- Redacts query params matching sensitive key patterns

---

→ **Next:** `workflows/04-analyze-findings.md`
