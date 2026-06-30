# Boundaries -- human-writing

## In scope

- Normalize AI-telltale punctuation
- Remove or replace decorative Unicode symbols when safe
- Normalize hidden spacing characters
- Remove unnecessary emoji or replace them with plain-text equivalents
- Clean markdown, docs, comments, logs, and prose while preserving real language text

## Out of scope

- Translation between languages
- Full copywriting or tone rewriting
- SEO optimization
- Converting everything to ASCII by default
- Renaming identifiers, commands, filenames, paths, or URLs
- Modifying code or config semantics

## Routing rule

If the user primarily wants a rewrite, translation, or marketing polish, another writing or editing skill should lead. Use `/human-writing` only when normalization and preservation are central to the task.
