# Workflow 01 -- Assess Text

## Goal

Classify the input before changing anything.

## Step 1 -- Identify content type

Decide whether the input is primarily:
- prose or email
- markdown or docs
- code comments
- config or CLI text
- logs or program output
- quoted or verbatim source text

## Step 2 -- Mark exactness zones

Identify spans that should remain verbatim, such as:
- quoted source text
- commands, paths, URLs, identifiers, hashes
- code fences and config values

## Step 3 -- Choose normalization mode

- Standard mode: prose, markdown, docs
- Conservative mode: code-adjacent text, config, logs, CLI output
- Verbatim-first mode: large quoted blocks or source text that must stay exact

## Step 4 -- Decide whether this skill applies

Use `/human-writing` only if punctuation and symbol normalization is central to the task. If the task is mostly translation, full rewriting, or marketing copy, route elsewhere.
