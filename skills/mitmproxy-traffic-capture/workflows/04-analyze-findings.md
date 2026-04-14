# Workflow 04 — Analyze Findings
# mitmproxy-traffic-capture

---

## Step 1 — Run Analyzer

```powershell
# Windows — auto-find latest capture
$SKILL = "AI-OS\skills\mitmproxy-traffic-capture\scripts"

$latest = Get-ChildItem ".\captures\capture_*.json" -ErrorAction SilentlyContinue `
    | Sort-Object LastWriteTime -Desc | Select-Object -First 1

if ($latest) {
    Write-Host "Analyzing: $($latest.Name)"
    python "$SKILL\analyze.py" $latest.FullName
    Write-Host "Report saved: $($latest.BaseName)_analysis.md"
} else {
    Write-Host "No capture file found in .\captures\" -ForegroundColor Yellow
}
```

```bash
# Linux
SKILL="AI-OS/skills/mitmproxy-traffic-capture/scripts"
latest=$(ls -t ./captures/capture_*.json 2>/dev/null | head -1)
[ -n "$latest" ] && python3 "$SKILL/analyze.py" "$latest" || echo "No capture file found"
```

---

## Step 2 — Review Report

The analyzer produces `capture_YYYYMMDD_HHMMSS_analysis.md` with:

```markdown
## Summary
- Total requests: N
- Unique domains: N
- POST requests: N
- Error responses (4xx/5xx): N
- Capture duration: Xs

## Discovered Endpoints
[list of METHOD /path → status]

## Authentication Mechanism
[detected auth type and token format]

## Notable Findings
[unusual patterns, large payloads, repeated calls]

## Error Responses
[4xx/5xx list with details]

## Recommendations
[next steps for analysis or automation]
```

---

## Step 3 — Agent Supplementary Analysis

After running the script, the agent should also:

1. **Identify auth flow** — which endpoint issues tokens, what format
2. **Map endpoint dependencies** — which calls depend on prior responses
3. **Flag high-value endpoints** — POST /auth, POST /payment, etc.
4. **Note versioning** — `/v1/`, `/v2/` patterns
5. **Check rate limit headers** — `X-RateLimit-*`, `Retry-After`

---

## Output Contract

Follow `references/output-schema.md` for consistent output format.

→ **Next:** `workflows/05-cleanup.md`
