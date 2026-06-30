# Normalization Map -- human-writing

This file is the authoritative replacement map for safe normalization.

## Replace with plain-text equivalents

| Source class | Replace with |
|-------------|--------------|
| em dash, en dash | `-` |
| Unicode ellipsis | `...` |
| curly double quotes | `"` |
| curly single quotes | `'` |
| non-breaking space | regular space |
| thin space | regular space |
| zero-width space | remove |
| decorative bullet | `-` |
| Unicode arrows | `->`, `<-`, `^`, `v` |
| multiply sign | `x` |
| divide sign | `/` |
| box-drawing characters | plain-text equivalents |
| check symbols | `[OK]` or `*` |
| cross symbols | `[X]` or `x` |
| warning symbols | `[WARN]` |
| info symbols | `[INFO]` |
| unnecessary emoji | plain word or remove |

## Preserve

Do not normalize these by default:
- Vietnamese letters and accents
- other legitimate language-specific letters and marks
- quoted source text that must remain exact
- syntax-sensitive code and config characters
- filenames, paths, commands, URLs, identifiers, hashes, and program output

## Guiding rule

If a character is part of the language, preserve it.
If a character is decorative or AI-telltale punctuation, normalize it.
