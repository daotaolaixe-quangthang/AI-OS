# Language Preservation -- human-writing

The purpose of this skill is to clean punctuation and symbols without damaging real language text.

## Core rule

Alphabetic characters and marks that belong to a real language are not "unsafe Unicode". They are valid text and must be preserved.

This explicitly includes:
- Vietnamese letters and accents
- names, UI text, and prose in languages that use diacritics
- comments or documentation that contain legitimate language text

## Why this matters

A common failure mode in writing prompts is over-broad wording such as:
- only ASCII
- replace all non-ASCII
- any Unicode not on keyboard -> ASCII

Those rules often cause agents to delete accents and transliterate real language text, which is wrong for multilingual output.

## Correct examples

Correct:
- `"Ứng dụng này hỗ trợ tiếng Việt..." - không được mất dấu.`
- `Ghi chú: đừng đổi văn bản này thành khong dau.`

Incorrect:
- `"Ung dung nay ho tro tieng Viet..." - khong duoc mat dau.`
- `Ghi chu: dung doi van ban nay thanh khong dau.`

## Decision rule

When in doubt:
- preserve the language
- normalize only punctuation, hidden spaces, decorative symbols, and emoji
