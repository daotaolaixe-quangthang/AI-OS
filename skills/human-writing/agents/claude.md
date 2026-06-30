# Claude Adapter -- human-writing

## Load Order

```text
1. manifest.yaml
2. SKILL.md
3. agents/claude.md
4. workflows/01-assess-text.md
5. workflows/02-normalize-symbols.md
6. references/output-schema.md
```

## Activation

Invoke with: `/human-writing`

## Routing

| User Task | Workflow |
|-----------|----------|
| Classify text and risk | `workflows/01-assess-text.md` |
| Apply normalization | `workflows/02-normalize-symbols.md` |
| Verify accents and verbatim zones | `workflows/03-verify-language-preservation.md` |
| Final delivery | `workflows/04-final-check.md` |

## Claude-specific discipline

- Preserve legitimate language text, including Vietnamese accents.
- Do not transliterate to ASCII unless explicitly requested.
- Keep responses concise and output-first.
- Use notes only when a boundary or preservation choice matters.
