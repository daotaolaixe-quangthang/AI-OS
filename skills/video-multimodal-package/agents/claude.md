# Claude Adapter -- video-multimodal-package

## Agent Profile

- **Ingest method:** read local files lazily in the declared order
- **Execution:** can run local packaging scripts and validate outputs
- **Context strategy:** start from package metadata, then drill into transcript or frames only when needed

---

## Load Order

```
1. manifest.yaml
2. SKILL.md
3. agents/claude.md  <- this file
4. workflows/<relevant>.md
5. references/output-schema.md  <- only when writing or verifying artifacts
```

Load only the workflow needed for the current task.
Do not pre-load every reference file.

---

## Activation

Invoke with: `/video-multimodal-package`

---

## Task Routing

| User Task | Workflow |
|-----------|----------|
| Verify environment or dependencies | `workflows/01-environment-setup.md` |
| Package a local MP4 or screen recording | `workflows/02-package-video.md` |
| Review an existing package efficiently | `workflows/03-review-output.md` |
| Remove temp artifacts or wrap up | `workflows/04-cleanup.md` |

---

## Execution Notes

1. Prefer `balanced` mode unless the user explicitly wants lower cost or higher fidelity.
2. Keep processing local-first; do not suggest cloud transcription as an automatic fallback.
3. If packaging succeeds, review outputs in this order: `package.json`, `summary.md`, `timeline.json`.
4. If warnings are present, surface them before making claims about full video understanding.
5. When frame or transcript detail is not needed, stop at the summary and timeline.

---

## Output Discipline

- Follow `references/output-schema.md` for all outputs.
- Keep artifact paths relative inside `package.json`.
- Treat `timeline.json` as the main structured reasoning artifact.
- Treat `artifacts/preview.html` as human-review only, not the primary agent input.
