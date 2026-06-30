---
name: human-writing
version: 0.1.0
license: MIT
activation: /human-writing
description: >
  Use this skill when you need to normalize AI-telltale punctuation and decorative
  Unicode symbols while preserving real language text, including Vietnamese accents.
metadata:
  author: AI-OS Contributors
  created: 2026-04-24
  last_reviewed: 2026-04-24
  review_interval_days: 90
---

# /human-writing -- Plain-Text Normalization Without Losing Real Language Text

Use this skill when text needs safer, more human-looking punctuation and symbol cleanup, but the actual language must remain intact. It is especially useful when you need to preserve Vietnamese accents while removing AI-style punctuation, hidden spaces, decorative Unicode, or unnecessary emoji.

## Trigger

Invoke this skill with requests like:

- `/human-writing clean this markdown but keep Vietnamese accents intact`
- `normalize this text so it uses plain punctuation instead of AI-looking Unicode`
- `clean these curly quotes, bullets, and em dashes in my README`
- `make this terminal-safe without transliterating Vietnamese`
- `remove decorative symbols and hidden spaces from this config comment block`

**Does NOT apply when:**

- The user wants translation between languages
- The user wants a full tone rewrite, copywriting pass, or SEO rewrite without a normalization goal
- The user explicitly asks to convert everything to ASCII or remove accents

# Objective

Help the agent normalize punctuation, hidden spacing, decorative symbols, and emoji while preserving legitimate language text, verbatim source text, and syntax-sensitive content.

# Read Order

**Step 0 -- Agent self-identify**
Check if `agents/<your-agent-name>.md` exists. If yes, read it first for agent-specific routing notes.

**Step 1 -- Boundaries and risk**
Read `rules/safety.md`, `rules/boundaries.md`, and `workflows/01-assess-text.md` before changing text.

**Step 2 -- Main normalization**
Read `workflows/02-normalize-symbols.md` and apply only the replacement classes allowed by `references/normalization-map.md`.

**Step 3 -- Preservation verification**
Read `workflows/03-verify-language-preservation.md` whenever the text contains Vietnamese, other diacritics, code/config syntax, or verbatim zones.

**Step 4 -- Final delivery**
Read `workflows/04-final-check.md` before returning the final output.

**Reference on demand**
- `references/output-schema.md` -- output contract
- `references/normalization-map.md` -- exact replacement classes and exclusions
- `references/language-preservation.md` -- why accents and real language text must survive
- `references/troubleshooting.md` -- common failure modes
- `rules/naming.md` -- canonical terminology for notes and warnings
- `rules/data-handling.md` -- handling secrets and sensitive logs

# Operating Rules

1. Preserve legitimate language letters and diacritics, including Vietnamese accents.
2. Do not strip accents or transliterate text unless the user explicitly asks.
3. Treat quoted source text, filenames, commands, identifiers, URLs, hashes, and program output as verbatim by default.
4. For code, config, JSON, YAML, shell snippets, and logs, normalize only safe presentation text and never break syntax.
5. Default to minimal edits. Normalize only the targeted punctuation and symbol classes listed in `references/normalization-map.md`.
6. If a requested cleanup conflicts with language preservation or exact syntax, leave the risky text unchanged and say why.
7. Return normalized text first. Add notes or warnings only when they help the user understand an important boundary.

# Deliverables

- Normalized text
- Optional `Normalization Notes`
- Optional `Preservation Warnings`

# Reference Files

| File | Purpose | Load When |
|------|---------|-----------|
| `rules/safety.md` | Hard safety and exactness boundaries | Before changing any text |
| `rules/boundaries.md` | Scope limits and hand-off rules | When deciding whether this skill applies |
| `workflows/01-assess-text.md` | Input classification and risk selection | First workflow for any task |
| `workflows/02-normalize-symbols.md` | Canonical normalization sequence | When applying replacements |
| `workflows/03-verify-language-preservation.md` | Accent and verbatim preservation checks | When text includes Vietnamese, diacritics, or syntax-sensitive content |
| `workflows/04-final-check.md` | Final delivery checklist | Before returning output |
| `references/output-schema.md` | Output contract | Before final response |
| `references/normalization-map.md` | Replacement map and exclusions | When deciding what can change |
| `references/language-preservation.md` | Rationale and examples for preserving real language text | When accents or non-English text are present |
| `references/troubleshooting.md` | Recovery patterns for common failures | When the first pass goes wrong |
