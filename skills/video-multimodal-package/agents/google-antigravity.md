# Google-Antigravity Adapter -- video-multimodal-package

## Load Order

```
1. manifest.yaml
2. SKILL.md
3. agents/google-antigravity.md  <- this file
4. workflows/<relevant>.md
5. references/output-schema.md  <- when checking artifact shape
```

Load narrowly. Start with the workflow that matches the task.

## Activation

Invoke with: `/video-multimodal-package`

## Task Routing

| User Task | Workflow |
|-----------|----------|
| Setup or dependency check | `workflows/01-environment-setup.md` |
| Create a multimodal package from local video | `workflows/02-package-video.md` |
| Inspect an existing package | `workflows/03-review-output.md` |
| Cleanup | `workflows/04-cleanup.md` |

## Execution Notes

- Prefer artifact-first reasoning over raw video inspection.
- Use `balanced` mode as the default recommendation.
- Preserve the hard frame caps: 8, 16, or 32 depending on mode.
- If transcript generation is degraded, keep the package valid and surface the warning instead of inventing text.

## Output Discipline

Follow `references/output-schema.md` for all outputs.
Prioritize `package.json`, `summary.md`, and `timeline.json` before transcript or frame-level detail.
