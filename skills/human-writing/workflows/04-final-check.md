# Workflow 04 -- Final Check

## Goal

Return a clean result with the smallest necessary explanation.

## Final checklist

1. The main output is the normalized text.
2. Legitimate language text is intact.
3. Only approved punctuation and symbol classes were changed.
4. Syntax-sensitive or verbatim spans stayed untouched unless explicitly requested.
5. Notes are present only if they add meaningful value.
6. Warnings are present only if something was intentionally left unchanged for safety.

## Response style

Prefer this order:
1. normalized text
2. optional `Normalization Notes`
3. optional `Preservation Warnings`
