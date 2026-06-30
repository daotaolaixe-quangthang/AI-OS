# Example 01 -- Preserve Vietnamese While Cleaning Punctuation

## Use Case

A user wants README text cleaned up so it copies safely into markdown and terminals, but the Vietnamese text must stay intact.

## Invocation

```text
/human-writing clean this README paragraph, keep Vietnamese accents, and only normalize punctuation and decorative symbols
```

## Input

```text
“Ứng dụng này hỗ trợ tiếng Việt…” • Dùng cho email, docs, và log → không được mất dấu.
```

## Expected Output

```text
"Ứng dụng này hỗ trợ tiếng Việt..." - Dùng cho email, docs, và log -> không được mất dấu.
```

## Why This Is Correct

- Curly quotes were normalized to straight quotes.
- The Unicode ellipsis was normalized to `...`.
- The decorative bullet became `-`.
- The arrow became `->`.
- The Vietnamese text stayed intact.
