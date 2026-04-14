# Antigravity (Google DeepMind) Adapter
# Skill: mitmproxy-traffic-capture

## Agent Profile

- **Ingest method:** File read + MCP tools (gpm-bridge)
- **Execution:** Can run PowerShell/bash scripts directly via `run_command`
- **Context capacity:** Very large — but use lazy loading for performance
- **Special capability:** GPM browser CDP integration for browser capture mode

---

## How to Load This Skill

Load in this order — skip files not relevant to the current task:

```
1. manifest.yaml          ← always load first (metadata + file map)
2. SKILL.md               ← always load (objective + read order + decision tree)
3. agents/google-antigravity.md  ← this file
4. rules/<relevant>.md    ← load based on task type
5. workflows/<relevant>.md ← load only the workflow matching current task
6. references/output-schema.md ← load when producing final output
```

**Do NOT load all files at once.** Load on demand as the task unfolds.

---

## Available Tools (MCP)

This agent has access to MCP tools. Use them instead of asking the user to run commands:

| Task | Tool to Use |
|------|------------|
| Run PowerShell command | `run_command` |
| Read a file | `view_file` |
| Write a file | `write_to_file` |
| Check if file exists | `run_command` with `Test-Path` |
| Take screenshot | `mcp_gpm-bridge_screenshot_tab` |
| Control browser | `mcp_gpm-bridge_*` tools |

---

## Task Routing

| User Task | Load Workflow |
|-----------|--------------|
| First-time setup / install | `workflows/01-environment-setup.md` |
| Capture Windows desktop app | `workflows/02-start-capture.md` → Method A or B |
| Capture browser with OAuth | `workflows/02-start-capture.md` → Method CDP |
| Capture bundled SSL app (libssl) | `workflows/02-start-capture.md` → Method B |
| Fake/spoof a response | `workflows/02b-fake-response.md` |
| Sanitize captured records | `workflows/03-sanitize-records.md` |
| Analyze and report | `workflows/04-analyze-findings.md` |
| Cleanup after session | `workflows/05-cleanup.md` |

---

## Execution Notes

1. **Always check port 8080** with `netstat -ano | findstr :8080` before starting
2. **Run scripts directly** — don't paraphrase script steps; use `run_command`
3. **For GPM/browser capture** — use `mcp_gpm-bridge_js_execute` for CDP control
4. **After capture** — always auto-run `scripts/analyze.py` on the result file
5. **Cleanup is mandatory** — run `workflows/05-cleanup.md` even if capture failed

---

## Output Discipline

- Use `references/output-schema.md` for final output format
- Produce both: Markdown summary + JSON findings
- Redact tokens to: `Bearer eyJ...[REDACTED]` (first 30 chars only)
- File naming: `captures/capture_YYYYMMDD_HHMMSS.json`

---

## Context Limits (even at 1M tokens — be disciplined)

| Priority | Files to load |
|----------|--------------|
| Always | `manifest.yaml`, `SKILL.md`, this adapter |
| Task-specific | 1-2 workflow files max per task |
| On demand | `references/` only when needed |
| Never preload | All `scripts/` files, all `templates/` |
