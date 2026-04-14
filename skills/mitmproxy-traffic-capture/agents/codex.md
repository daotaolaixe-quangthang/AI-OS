# Codex (OpenAI) Adapter
# Skill: mitmproxy-traffic-capture

## Agent Profile

- **Ingest method:** File read, system prompt injection
- **Execution:** Can run code via code interpreter (if enabled)
- **Context:** 128k tokens — be concise

---

## How to Load This Skill

Load in system prompt or first message:

```
Skill: mitmproxy-traffic-capture
Load: manifest.yaml → SKILL.md → relevant workflow
```

---

## Task Routing

| User Task | Workflow |
|-----------|---------|
| Setup | `workflows/01-environment-setup.md` |
| Capture | `workflows/02-start-capture.md` |
| Analyze | `workflows/04-analyze-findings.md` |
| Cleanup | `workflows/05-cleanup.md` |

---

## Execution Notes

1. Prefer Python scripts from `scripts/` over inline code
2. Always confirm OS platform (Windows/Linux) before generating commands
3. Keep responses focused — load only the workflow for the current step

---

## Output Discipline

Follow `references/output-schema.md`.
Redact tokens to first 30 chars + `...[REDACTED]`.
