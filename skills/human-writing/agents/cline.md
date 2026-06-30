# Cline Adapter -- human-writing

## Load Order

```text
1. manifest.yaml
2. SKILL.md
3. agents/cline.md
4. workflows/01-assess-text.md
5. workflows/02-normalize-symbols.md
6. references/output-schema.md
```

## Activation

Invoke with: `/human-writing`

## Task Routing

| User Task | Workflow |
|-----------|----------|
| Input classification | `workflows/01-assess-text.md` |
| Symbol cleanup | `workflows/02-normalize-symbols.md` |
| Accent and syntax verification | `workflows/03-verify-language-preservation.md` |
| Final delivery | `workflows/04-final-check.md` |

## Output Discipline

Return normalized text first. Keep diffs or notes minimal unless the host task explicitly needs them.
