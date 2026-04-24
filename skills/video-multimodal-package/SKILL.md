---
name: video-multimodal-package
version: 0.1.3
license: MIT
activation: /video-multimodal-package
description: >-
  Use this skill when you need to turn an MP4 or other local video into a compact,
  agent-readable multimodal package instead of handing an AI the raw video. It is
  for extracting representative frames, timestamped speech transcript, merged
  timeline context, and a summary that any AI agent can load lazily. Activates on:
  package video for AI, extract key frames and transcript, summarize MP4 for any
  agent, convert a screen recording into agent-readable artifacts.
metadata:
  author: AI-OS Contributors
  version: 0.1.3
  created: 2026-04-22
  last_reviewed: 2026-04-24
  review_interval_days: 90
---

# /video-multimodal-package — Multimodal Video Packaging for AI Agents

This skill turns a local MP4 or similar video into a compact multimodal package that any AI agent can read: selected frames, timestamped transcript, merged timeline context, and a summary.

Current status: stable for the local packaging pipeline. The skill includes deterministic packaging scripts, agent adapters, eval scaffolding, and the canonical artifact contract for release-ready registry indexing and reuse.

## Trigger

Invoke this skill with requests like:

- `/video-multimodal-package package this MP4 for agent review`
- `extract key frames and transcript from this MP4`
- `summarize this screen recording for any AI agent`
- `turn this walkthrough video into agent-readable artifacts`

**Does NOT apply when:**

- The user only wants to trim, transcode, compress, or convert a video file
- The user only wants to burn subtitles into a video or edit the media itself

## Objective

Help the agent package a local video into a deterministic, local-first artifact set so downstream agents can understand the video without needing the raw MP4 as their primary input.

## Read Order

**Step 0 — Agent self-identify**
Check if `agents/<your-agent-name>.md` exists. If yes, read it first for agent-specific loading instructions.

**Step 1 — Environment and safety**
Read `workflows/01-environment-setup.md`, `rules/safety.md`, and `rules/boundaries.md` before proposing or running any packaging flow.

**Step 2 — Main packaging workflow**
Read `workflows/02-package-video.md` to follow the canonical packaging sequence and mode selection.

**Step 3 — Review outputs**
Read `workflows/03-review-output.md` before consuming an existing package or handing it to another agent.

**Step 4 — Cleanup policy**
Read `workflows/04-cleanup.md` when packaging work is complete or interrupted.

**Reference on demand**
- `references/output-schema.md` — required artifact names and JSON structure
- `references/frame-selection-policy.md` — representative frame caps and selection rules
- `references/transcription-backends.md` — backend choice and normalization rules
- `references/troubleshooting.md` — common failure modes and expected recovery paths
- `rules/naming.md` — deterministic filenames and section ordering
- `rules/data-handling.md` — transcript and artifact sensitivity handling

## Operating Rules

1. Default to local-first processing and never upload video, audio, or transcript data to third-party services unless the user explicitly asks.
2. Prefer condensed package artifacts over the raw MP4 when handing context to another agent.
3. Treat representative-frame caps as mandatory budget controls; the target caps are 8 frames for fast, 16 for balanced, and 32 for detail.
4. Keep timestamps deterministic in filenames and JSON fields so transcript and frame alignment stays reproducible.
5. Write packaged output to the working project or user-selected output directory, never into the skill folder itself.
6. Treat transcript output as potentially sensitive because spoken audio may contain secrets or PII.
7. Use the declared contract in `references/output-schema.md` rather than inventing ad hoc artifact names or shapes.

## Deliverables

- `package.json` — top-level artifact manifest for agents
- `summary.md` — concise multimodal summary and warnings
- `timeline.json` — merged transcript and frame timeline
- `transcript.json` and `transcript.srt` — timestamped speech transcript outputs
- `frames/` — selected representative frames with deterministic timestamped filenames
- `artifacts/report.json` — processing metadata and warnings
- Optional `artifacts/preview.html` — visual review output for humans

## Reference Files

| File | Purpose | Load When |
|------|---------|-----------|
| `workflows/01-environment-setup.md` | Environment prerequisites | Always |
| `rules/safety.md` | Local-first and data-handling guardrails | Before proposing execution |
| `rules/boundaries.md` | Scope limits and output-location rules | Before routing the task |
| `workflows/02-package-video.md` | Canonical packaging sequence | When preparing or running packaging |
| `workflows/03-review-output.md` | Artifact reading order for agents | When a package already exists |
| `references/output-schema.md` | Output format specification | Before writing or reading artifacts |
| `references/frame-selection-policy.md` | Frame cap and selection logic | When discussing token budget or image count |
| `references/transcription-backends.md` | Transcript backend policy | When selecting or troubleshooting STT |
| `references/troubleshooting.md` | Failure modes and recovery | When packaging does not behave as expected |
