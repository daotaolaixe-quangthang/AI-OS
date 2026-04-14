# Claude (Anthropic) Adapter
# Skill: mitmproxy-traffic-capture

## Agent Profile

- **Ingest method:** File read via `view_file` or direct attachment
- **Execution:** Cannot run commands — provides instructions for user to execute
- **Context capacity:** 200k tokens — prefer concise loading

---

## How to Load This Skill

```
1. manifest.yaml          ← metadata and file map
2. SKILL.md               ← objective, read order, decision tree
3. agents/claude.md       ← this file
4. workflows/<relevant>.md ← only the workflow for the current task
5. references/output-schema.md ← when producing final output
```

Load only what the task requires. Avoid loading all reference files upfront.

---

## Task Routing

| User Task | Load Workflow |
|-----------|--------------|
| Environment setup | `workflows/01-environment-setup.md` |
| Capture Windows app | `workflows/02-start-capture.md` |
| Fake response | `workflows/02b-fake-response.md` |
| Sanitize records | `workflows/03-sanitize-records.md` |
| Analyze findings | `workflows/04-analyze-findings.md` |
| Cleanup | `workflows/05-cleanup.md` |

---

## Execution Notes

Since Claude cannot run commands directly:
1. **Provide complete, copy-paste-ready commands** — no fragments
2. **One terminal block per step** — don't mix Windows/Linux in same block
3. **Always label** which terminal to use: PowerShell (Admin) vs regular PowerShell vs bash
4. **Include verification step** after each major action
5. **For cleanup** — always provide the manual cleanup commands even if previous steps failed

---

## Output Discipline

- Use `references/output-schema.md` for final output format
- Prefer: concise Markdown summary + structured JSON findings
- Redact tokens: first 30 chars + `...[REDACTED]`
- Always include file paths where output is saved
