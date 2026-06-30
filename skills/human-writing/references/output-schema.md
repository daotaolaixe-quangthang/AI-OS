# Output Schema -- human-writing

This skill is normalization-first. The default output should be the cleaned text itself, not a verbose report.

## Default Output

Return only the normalized text when the task is straightforward.

## Optional Sections

Add these sections only when they materially help the user:

### Normalization Notes

Use this when you need to summarize non-obvious replacements or explain why only part of the text changed.

### Preservation Warnings

Use this when you intentionally left text unchanged because of:
- verbatim source text
- quoted content that must stay exact
- syntax-sensitive code or config
- ambiguous characters that might be semantic, not decorative

## Conceptual Schema

```json
{
  "normalized_text": "string",
  "changes_applied": [
    "optional summary of important replacements"
  ],
  "preservation_warnings": [
    "optional warning about intentionally untouched text"
  ]
}
```

## Contract Rules

1. `normalized_text` is mandatory as the primary deliverable.
2. `changes_applied` is optional and should stay short.
3. `preservation_warnings` is optional and should only appear when exactness or safety boundaries mattered.
4. Never use notes to repeat the entire input.
5. Never claim text was normalized if legitimate language characters were stripped or transliterated.
