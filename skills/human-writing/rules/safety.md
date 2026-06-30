# Safety Rules -- human-writing

## RULE S-01 -- Preserve real language text

Preserve legitimate language letters and marks, including Vietnamese accents. Do not strip accents, transliterate to ASCII, or rewrite words into unaccented text unless the user explicitly asks.

## RULE S-02 -- Respect verbatim zones

Treat the following as exact by default unless the user explicitly asks to rewrite them:
- quoted source text
- filenames and paths
- commands and shell snippets
- URLs, hashes, tokens, identifiers, and program output
- config values and syntax-sensitive code

## RULE S-03 -- Do not break syntax

In code, config, JSON, YAML, shell, logs, and CLI help text, only normalize presentation text that is clearly safe to change. If punctuation could be syntactic, leave it unchanged.

## RULE S-04 -- Normalize only approved classes

Only normalize the punctuation, spacing, symbol, and emoji classes listed in `references/normalization-map.md`. Do not invent broader cleanup rules.

## RULE S-05 -- Prefer minimal edits

If the user asks for cleanup, do the smallest safe transformation that solves the punctuation and symbol problem. This skill is not a general rewrite engine.

## RULE S-06 -- Escalate ambiguity by preserving

If a character may be semantic rather than decorative, preserve it and explain the boundary briefly instead of guessing.
