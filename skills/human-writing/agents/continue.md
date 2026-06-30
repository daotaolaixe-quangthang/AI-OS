# Continue Adapter -- human-writing

## Load Order

```text
1. manifest.yaml
2. SKILL.md
3. agents/continue.md
4. workflows/01-assess-text.md
5. workflows/02-normalize-symbols.md
6. references/output-schema.md
```

## Activation

Invoke with: `/human-writing`

## Task Routing

| User Task | Workflow |
|-----------|----------|
| Assess text type | `workflows/01-assess-text.md` |
| Normalize safe classes | `workflows/02-normalize-symbols.md` |
| Preserve language and verbatim spans | `workflows/03-verify-language-preservation.md` |
| Final check | `workflows/04-final-check.md` |

## Output Discipline

Stay normalization-only by default. Do not escalate into broader rewriting unless the caller explicitly requests it.
