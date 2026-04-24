# Continue Adapter -- video-multimodal-package

## Load Order

```
1. manifest.yaml
2. SKILL.md
3. agents/continue.md  <- this file
4. workflows/<relevant>.md
```

Prefer the smallest set of files needed for the current step.

## Activation

Invoke with: `/video-multimodal-package`

## Task Routing

| User Task | Workflow |
|-----------|----------|
| Check environment readiness | `workflows/01-environment-setup.md` |
| Create multimodal package | `workflows/02-package-video.md` |
| Read existing output package | `workflows/03-review-output.md` |
| Cleanup intermediates | `workflows/04-cleanup.md` |

## Execution Notes

- Start from local file paths, not remote URLs.
- Recommend `balanced` mode when the user does not specify one.
- Keep transcript output backend-agnostic at the artifact level.
- Use the summary and timeline to minimize token usage during follow-up analysis.

## Output Discipline

Follow `references/output-schema.md` for all outputs.
Use `timeline.json` as the default bridge between visual and spoken context.
