# Workflow 03 -- Verify Language Preservation

## Goal

Catch the failure mode where normalization accidentally strips accents or rewrites real language text.

## Checklist

- Are Vietnamese accents still present where they existed before?
- Were any words transliterated to plain ASCII without being requested?
- Did any quoted source text change unexpectedly?
- Did any commands, identifiers, paths, or URLs change?
- Did any code or config delimiters change in a way that could affect syntax?

## Hard stop conditions

If any answer above is yes, revert the risky change and keep the original text for that span.

## Example of correct behavior

Correct:
- `"Ứng dụng hỗ trợ tiếng Việt..." - Giữ nguyên dấu.`

Incorrect:
- `"Ung dung ho tro tieng Viet..." - Giu nguyen dau.`

The skill must normalize punctuation, not erase the language.
