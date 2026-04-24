# Operational Boundaries — video-multimodal-package

## RULE B-01 — Start From a Local Video File

Version 1 of this skill is defined around a local video file path.

Expected inputs start with a file already present on disk, typically:
- `.mp4`
- `.mov`
- `.mkv`
- `.webm`

Downloading media from URLs is outside this skill's core contract.

---

## RULE B-02 — Packaging Is Not Editing

This skill applies when the goal is to make a video understandable to an AI agent.

It does **not** apply when the user only wants to:
- trim a clip
- transcode formats
- compress a video
- create a GIF
- burn or style subtitles
- perform timeline editing

Route those tasks to a video-editing or ffmpeg-transcoding workflow instead.

---

## RULE B-03 — The Output Is a Condensed Reasoning Package

The purpose of this skill is to create a compact artifact set, not an exhaustive archive of every frame.

Do not promise:
- full-frame OCR archive
- exhaustive visual logging of the whole video
- complete semantic understanding without downstream agent reasoning

The package is designed to be sufficient for review, summary, and follow-up analysis.

---

## RULE B-04 — Scripts Become Authoritative Once Added

When the execution layer exists, scripts in `scripts/` are the authoritative implementation.

Until then, the authoritative source of truth is the reasoning layer:
- `SKILL.md`
- `rules/`
- `workflows/`
- `references/output-schema.md`

Do not improvise a different output layout than the documented contract.

---

## RULE B-05 — Write Outputs to Project Space, Not Skill Space

Package output should go to the project being analyzed or another user-selected output folder:

```text
<project_root>/<output>/<video_stem>/
```

Never write generated package artifacts into the installed skill folder.

---

## RULE B-06 — Review Order Matters

When a package already exists, agents should read artifacts in this order:
1. `package.json`
2. `summary.md`
3. `timeline.json`
4. transcript or frames on demand

Do not start with the raw MP4 if the package already exists and is complete.
