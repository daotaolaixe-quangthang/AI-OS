# Data Handling -- human-writing

This skill often touches docs, logs, config snippets, and comments that may contain sensitive information.

## Rules

1. Do not repeat secrets, tokens, or credentials in notes unless absolutely necessary.
2. If logs or configs contain sensitive strings, normalize only what is needed and avoid echoing the full content in summaries.
3. Preserve structure where possible so users can safely diff the normalized output against the original.
4. If the user provides private text, do not invent examples that expose or extend it.
