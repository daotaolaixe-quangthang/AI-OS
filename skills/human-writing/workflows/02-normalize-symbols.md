# Workflow 02 -- Normalize Symbols

## Goal

Apply only the approved replacement classes without damaging language text or syntax.

## Sequence

1. Preserve language letters and diacritics first.
2. Preserve verbatim zones from Workflow 01.
3. Normalize punctuation and symbols from `references/normalization-map.md`.
4. Normalize hidden spaces.
5. Remove or replace unnecessary emoji and decorative marks.
6. Stop before any broader rewrite begins.

## Default replacement classes

- em dash and en dash -> `-`
- Unicode ellipsis -> `...`
- curly quotes -> straight quotes
- decorative bullets -> `-`
- Unicode arrows -> `->`, `<-`, `^`, `v`
- box drawing -> plain-text equivalents
- check/cross/warning/info symbols -> text equivalents
- hidden spacing characters -> regular spaces or removal
- unnecessary emoji -> plain word or removal

## Do not change

- Vietnamese letters or accents
- other legitimate language letters and marks
- syntax characters that may affect code or config behavior
- exact quoted text unless requested
