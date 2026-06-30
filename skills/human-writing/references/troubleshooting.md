# Troubleshooting -- human-writing

## Problem: The agent keeps stripping accents

Cause:
- Another higher-priority instruction is still forcing ASCII-only output.

Fix:
- Re-check top-level system or project instructions.
- Replace any rule like `replace all non-ASCII` with language-preserving wording.
- Keep the preservation rule stronger than the punctuation-normalization rule.

## Problem: Code or config changed in unsafe ways

Cause:
- Normalization was applied too broadly in syntax-sensitive text.

Fix:
- Re-run Workflow 01 and choose conservative mode.
- Mark commands, paths, URLs, identifiers, and config values as verbatim zones.

## Problem: Quoted source text was altered

Cause:
- Verbatim zones were not identified first.

Fix:
- Restore the quoted text exactly.
- Only normalize surrounding commentary if requested.

## Problem: The skill over-triggers on general writing tasks

Cause:
- Trigger wording is too broad.

Fix:
- Route `/human-writing` only when normalization and preservation are central.
- Let a broader writing or editing skill lead when the task is mainly rewriting.
