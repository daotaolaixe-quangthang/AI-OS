# Continue.dev Adapter
# Skill: mitmproxy-traffic-capture

## Agent Profile

- **Ingest method:** `@file`, `@folder`, or context providers
- **Execution:** Via integrated terminal (user-approved)
- **Context:** Varies by underlying model

---

## How to Load This Skill

Use Continue's `@file` or `@folder` context:

```
@file AI-OS/skills/mitmproxy-traffic-capture/SKILL.md
@file AI-OS/skills/mitmproxy-traffic-capture/workflows/02-start-capture.md
```

Or add the entire skill as a folder context:
```
@folder AI-OS/skills/mitmproxy-traffic-capture
```

---

## Task Routing

| User Task | Context to Inject |
|-----------|------------------|
| Setup | `@file workflows/01-environment-setup.md` |
| Capture | `@file workflows/02-start-capture.md` |
| Fake response | `@file workflows/02b-fake-response.md` |
| Analyze | `@file workflows/04-analyze-findings.md` |
| Cleanup | `@file workflows/05-cleanup.md` |

---

## Output Discipline

Follow `references/output-schema.md` for all final outputs.
Redact tokens: first 30 chars + `...[REDACTED]`.
