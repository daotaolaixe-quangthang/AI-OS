# Codex Adapter -- human-writing

## Load Order

```text
1. manifest.yaml
2. SKILL.md
3. agents/codex.md
4. workflows/01-assess-text.md
5. workflows/02-normalize-symbols.md
6. references/output-schema.md
```

## Activation

Invoke with: `/human-writing`

## Task Routing

| User Task | Workflow |
|-----------|----------|
| Determine whether text is syntax-sensitive | `workflows/01-assess-text.md` |
| Apply approved normalization classes | `workflows/02-normalize-symbols.md` |
| Re-check accents and exact strings | `workflows/03-verify-language-preservation.md` |
| Return normalized result | `workflows/04-final-check.md` |

## Codex-specific discipline

Bias toward conservative changes around code, config, commands, and quoted source text. Keep legitimate language text intact.
