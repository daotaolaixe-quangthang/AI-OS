# Workflow 02 — Package Video
# video-multimodal-package

> This is the canonical packaging workflow for turning a local video into an agent-readable multimodal bundle.

---

## Step 1 — Validate the Input Goal

Use this workflow only when the user wants to make a video understandable to an AI agent.

Good fit:
- package an MP4 for Claude, Codex, Continue, or another agent
- extract representative frames and transcript from a screen recording
- create a reusable video context bundle with deterministic outputs

Not a fit:
- simple transcoding or format conversion
- trimming or editing
- subtitle styling or burn-in

---

## Step 2 — Validate the Input Video

Expected input is a local file path.

Primary target:
- `.mp4`

Also compatible with the same packaging contract:
- `.mov`
- `.mkv`
- `.webm`

If the file is not local or not available yet, stop and get the source video onto disk before continuing.

---

## Step 3 — Choose a Packaging Mode

| Mode | Use when | Hard cap |
|------|----------|---------:|
| `fast` | user wants quick context at minimum cost | 8 |
| `balanced` | default for most videos | 16 |
| `detail` | tutorial, walkthrough, or higher timeline fidelity needed | 32 |

Mode selection affects:
- representative frame budget
- candidate extraction density
- transcript backend expectations
- review cost for downstream agents

---

## Step 4 — Follow the Packaging Sequence

The execution layer for this skill should follow this order:

1. Probe source video metadata
2. Extract candidate frames
3. Filter blur and near-duplicate frames
4. Score and select representative frames with timeline coverage
5. Extract audio track
6. Transcribe speech with timestamped segments
7. Merge transcript segments with selected frames into `timeline.json`
8. Write final package artifacts using the contract in `references/output-schema.md`

Do not change the artifact names or output layout ad hoc.

---

## Step 5 — Write the Output Package

Expected package layout:

```text
<output>/<video_stem>/
├── package.json
├── summary.md
├── timeline.json
├── transcript.json
├── transcript.srt
├── frames/
└── artifacts/
```

The package must be complete enough for another agent to begin with:
1. `package.json`
2. `summary.md`
3. `timeline.json`

---

## Step 6 — Handle Silent or Partial Cases Correctly

If the video has no audio track or no detected speech:
- still emit the package
- emit an empty but valid transcript structure
- add warnings in `package.json` and `summary.md`

If frame selection yields very few frames:
- still keep deterministic naming
- note the limitation in package warnings
- do not fabricate extra frames just to fill a cap

---

## Success Indicators

Packaging is considered successful when:
- final artifact names match the schema exactly
- selected frame count does not exceed the chosen mode cap
- transcript output is present or explicitly empty for silent media
- `timeline.json` links transcript context and selected frames coherently
- another agent can start from `package.json` without opening the raw MP4 first

---

## Next

After a package exists, move to:
- `workflows/03-review-output.md` for artifact reading order
- `workflows/04-cleanup.md` for transient-file cleanup policy
