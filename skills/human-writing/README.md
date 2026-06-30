# human-writing

`/human-writing` is a normalization-first AI-OS skill for cleaning AI-telltale punctuation, decorative Unicode, hidden spacing, and unnecessary emoji without damaging real language text.

The most important invariant is simple:
- Preserve legitimate language text, including Vietnamese accents.
- Do not strip accents.
- Do not transliterate to ASCII unless the user explicitly asks.
- Only normalize punctuation and symbols that are safe to replace.

---

## Activate This Skill

Use the slash invocation:

```text
/human-writing
```

Or point your AI agent directly to this folder:

```text
AI-OS/skills/human-writing
```

---

## What This Skill Is For

Use this skill when you need to:
- clean curly quotes, em dashes, ellipsis characters, decorative bullets, arrows, or emoji
- make prose, markdown, docs, README files, comments, logs, or CLI text easier to copy and reuse
- preserve Vietnamese or other legitimate language text while removing AI-looking punctuation
- normalize comment or documentation text near code or config without breaking syntax

## What This Skill Is Not For

This skill is not for:
- translation between languages
- full copywriting or tone rewrites
- converting everything to ASCII by default
- changing identifiers, commands, filenames, URLs, or quoted source text unless explicitly requested

---

## Core Behavior

### Preserve

- Vietnamese letters and accents
- Other legitimate language-specific letters and marks
- Quoted source text that must stay exact
- Syntax-sensitive code, config, commands, paths, and identifiers

### Normalize

- em dash and en dash -> `-`
- Unicode ellipsis -> `...`
- curly quotes -> straight quotes
- decorative bullets -> `-`
- Unicode arrows -> `->`, `<-`, `^`, `v`
- hidden spacing characters -> normal space or removal
- decorative symbols and emoji -> plain-text equivalents when safe

See [references/normalization-map.md](references/normalization-map.md) for the full map.

---

## Before and After

### Example 1 -- Vietnamese prose

Before:

```text
“Ứng dụng này hỗ trợ tiếng Việt…” • Dùng cho email, docs, và log → không được mất dấu.
```

After:

```text
"Ứng dụng này hỗ trợ tiếng Việt..." - Dùng cho email, docs, và log -> không được mất dấu.
```

Only punctuation and symbols changed. The Vietnamese text stayed intact.

### Example 2 -- Markdown and comments

Before:

```text
- Use this tool — it is "fast" … and works well.
# Ghi chú: giữ nguyên tiếng Việt, đừng đổi thành khong dau.
```

After:

```text
- Use this tool - it is "fast" ... and works well.
# Ghi chú: giữ nguyên tiếng Việt, đừng đổi thành khong dau.
```

---

## Quick Import Guide

```text
1. manifest.yaml                  <- machine-readable metadata and triggers
2. SKILL.md                       <- AI entrypoint
3. agents/<your-agent>.md         <- adapter for your agent runtime
4. workflows/01-assess-text.md    <- classify the task and risk level
5. workflows/02-normalize-symbols.md
6. references/                    <- exact replacement rules and edge cases
```

---

## Status

Current packaged release:
- Version: `0.1.0`
- Status: `draft`

This means the skill is fully structured for AI-OS, but should still pass validator, security scan, smoke tests, and eval coverage before promotion to `stable`.
