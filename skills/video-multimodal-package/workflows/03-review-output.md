# Workflow 03 — Review Output
# video-multimodal-package

> Use this workflow when a multimodal package already exists and an agent needs to understand the video efficiently.

---

## Read Order

Agents should read package artifacts in this order:

1. `package.json`
2. `summary.md`
3. `timeline.json`
4. `transcript.json` or `transcript.srt` on demand
5. selected images in `frames/` on demand

This order minimizes token waste and prevents redundant inspection of the raw MP4.

---

## Step 1 — Read `package.json`

Use `package.json` to learn:
- source metadata
- selected mode
- frame cap and actual selected count
- transcript backend and language
- warnings or degraded states
- relative paths to all artifacts

If `package.json` is missing or malformed, the package should be treated as incomplete.

---

## Step 2 — Read `summary.md`

Use the summary to get the high-level storyline before drilling into individual assets.

Expected value from `summary.md`:
- what kind of video this is
- key checkpoints in the timeline
- what the selected frames represent
- low-confidence or missing areas

---

## Step 3 — Read `timeline.json`

Use `timeline.json` as the main structured reasoning artifact.

Each segment should connect:
- transcript text
- segment timestamps
- nearby representative frames
- selection reasons and confidence

This is the primary bridge between what is heard and what is seen.

---

## Step 4 — Read Detailed Artifacts Only When Needed

Open `transcript.json`, `transcript.srt`, or individual frames only when:
- summary ambiguity remains
- a specific timeline segment needs inspection
- a downstream task requires direct visual evidence

Do not start by loading every frame.

---

## Failure Review Rules

If a package contains warnings such as:
- no audio track
- no speech detected
- transcript backend unavailable
- very sparse frame coverage

surface those limits explicitly instead of assuming complete understanding.

---

## Success Indicators

Output review is working as intended when an agent can explain the video's high-level content after reading:
- `package.json`
- `summary.md`
- `timeline.json`

without needing to inspect the entire raw video first.
