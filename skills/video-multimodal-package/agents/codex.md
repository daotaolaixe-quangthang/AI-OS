# Codex Adapter -- video-multimodal-package

## Load Order

```
1. manifest.yaml
2. SKILL.md
3. agents/codex.md  <- this file
4. workflows/<relevant>.md
5. references/output-schema.md  <- only when validating output shape
```

Keep loading incremental and task-specific.

## Activation

Invoke with: `/video-multimodal-package`

## Task Routing

| User Task | Workflow |
|-----------|----------|
| Environment setup | `workflows/01-environment-setup.md` |
| Package video for downstream agents | `workflows/02-package-video.md` |
| Review an existing package | `workflows/03-review-output.md` |
| Cleanup | `workflows/04-cleanup.md` |

## Execution Notes

- Use this skill for video understanding packages, not editing pipelines.
- Preserve deterministic output naming so later tools can align transcript and frames by timestamp.
- Favor complete package validity over brittle all-or-nothing transcription behavior.
- If transcript generation fails locally, keep the package readable and explicit about the degraded state.

## Output Discipline

Follow `references/output-schema.md` for all outputs.
Agents should consume `package.json`, then `summary.md`, then `timeline.json` before inspecting raw transcript or images.
