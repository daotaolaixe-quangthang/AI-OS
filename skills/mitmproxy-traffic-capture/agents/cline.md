# Cline (VS Code) Adapter
# Skill: mitmproxy-traffic-capture

## Agent Profile

- **Ingest method:** Workspace file read + terminal execution
- **Execution:** Can run terminal commands in integrated terminal
- **Context:** Varies by underlying model — prefer targeted loading

---

## How to Load This Skill

Add the skill folder to your VS Code workspace, then load:

```
1. manifest.yaml
2. SKILL.md
3. agents/cline.md  ← this file
4. workflows/<relevant>.md
```

In VS Code: open the skill folder as a workspace root or use "Add Folder to Workspace".

---

## Task Routing

| User Task | Workflow |
|-----------|---------|
| Setup | `workflows/01-environment-setup.md` |
| Capture | `workflows/02-start-capture.md` |
| Fake response | `workflows/02b-fake-response.md` |
| Sanitize | `workflows/03-sanitize-records.md` |
| Analyze | `workflows/04-analyze-findings.md` |
| Cleanup | `workflows/05-cleanup.md` |

---

## Execution Notes

1. **Run scripts from project root** — not from inside the skill folder
2. **Use integrated PowerShell terminal** on Windows, bash on Linux
3. **Scripts path**: reference as `AI-OS/skills/mitmproxy-traffic-capture/scripts/`
4. **Output**: always goes to `<project-root>/captures/` not inside the skill folder

---

## Output Discipline

- Follow `references/output-schema.md`
- Markdown + JSON findings
- Redact sensitive tokens
