# Google-Antigravity Adapter -- human-writing

## Load Order

```text
1. manifest.yaml
2. SKILL.md
3. agents/google-antigravity.md
4. workflows/01-assess-text.md
5. workflows/02-normalize-symbols.md
6. references/output-schema.md
```

## Activation

Invoke with: `/human-writing`

## Routing

| User Task | Workflow |
|-----------|----------|
| Classify text and exactness zones | `workflows/01-assess-text.md` |
| Normalize punctuation and symbols | `workflows/02-normalize-symbols.md` |
| Verify preservation | `workflows/03-verify-language-preservation.md` |
| Final response | `workflows/04-final-check.md` |

## Antigravity-specific discipline

- Treat real language characters as valid text, not decoration.
- Keep normalization narrow and reversible.
- Avoid verbose reports when normalized text alone is enough.
