# Cline Adapter -- video-multimodal-package

## Load Order

```
1. manifest.yaml
2. SKILL.md
3. agents/cline.md  <- this file
4. workflows/<relevant>.md
```

Load the packaging workflow only when the task is about making a video understandable to an agent.

## Activation

Invoke with: `/video-multimodal-package`

## Task Routing

| User Task | Workflow |
|-----------|----------|
| Environment setup | `workflows/01-environment-setup.md` |
| Package local video into artifacts | `workflows/02-package-video.md` |
| Review existing package outputs | `workflows/03-review-output.md` |
| Cleanup temporary artifacts | `workflows/04-cleanup.md` |

## Execution Notes

- Do not route simple transcoding or editing requests to this skill.
- Keep output directories outside the skill folder.
- Respect deterministic filenames for selected frames.
- Prefer concise artifact review over loading every generated image.

## Output Discipline

Follow `references/output-schema.md` for all outputs.
Treat warnings in `package.json` as first-class status, not incidental metadata.
