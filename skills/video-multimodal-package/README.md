# video-multimodal-package

`video-multimodal-package` is an AI-OS skill for turning a local MP4 or similar video into a compact multimodal artifact package that any AI agent can read consistently.

Instead of sending the raw video directly to an agent, the finished skill is designed to produce a small, deterministic bundle:

- representative frames
- timestamped transcript
- merged timeline context
- agent-readable summary
- package metadata for lazy loading

## What problem this skill solves

AI agents are much more effective when they receive a condensed package instead of a dense raw video dump. This skill is intended for scenarios like:

- packaging a screen recording so Claude, Codex, or Continue can understand it
- extracting key frames and speech transcript from an MP4 for downstream reasoning
- building reusable video context artifacts that multiple agents can load in the same way

This skill is not for simple transcoding, trimming, GIF conversion, or subtitle burning.

## Outputs

The current output contract for the skill is:

```text
<output>/<video_stem>/
├── package.json
├── summary.md
├── timeline.json
├── transcript.json
├── transcript.srt
├── frames/
│   └── frame_0001_t0000012500ms.jpg
└── artifacts/
    ├── report.json
    └── preview.html   (optional)
```

## Modes

| Mode | Goal | Target cap |
|------|------|-----------:|
| `fast` | quickest affordable understanding | 8 frames |
| `balanced` | default for most videos | 16 frames |
| `detail` | more timeline coverage for tutorials and walkthroughs | 32 frames |

These caps exist to keep token usage under control and avoid feeding redundant frames to an agent.

## Current status

This skill is currently **stable**.

What already exists:

- activation and discovery metadata in `manifest.yaml`
- AI-facing entrypoint in `SKILL.md`
- safety, boundary, naming, and data-handling rules
- workflow documents for setup, packaging, output review, and cleanup
- canonical artifact contract in `references/output-schema.md`
- deterministic packaging scripts for frame extraction, audio extraction, transcription, timeline merge, and report generation
- agent adapters, summary template, smoke test, eval cases, and example usage

Release readiness completed in this repository includes:

- end-to-end runtime verification on local sample packaging flows
- registry integration through the AI-OS skill registry tooling and mirrors

## Activation and import

Use the slash invocation:

```text
/video-multimodal-package
```

Or point an agent to the folder directly:

```text
AI-OS/skills/video-multimodal-package
```

Recommended load order:

```text
1. manifest.yaml
2. SKILL.md
3. agents/<your-agent>.md
4. workflows/02-package-video.md
5. references/output-schema.md
6. references/frame-selection-policy.md
```

## Implementation direction

The execution layer reuses and adapts the proven visual pipeline originally developed in `E:\FfmpegTool`:

- frame extraction and candidate sampling
- blur filtering via Laplacian variance
- perceptual hash deduplication
- multi-metric frame scoring (sharpness, colorfulness, brightness, contrast, composition)

The multimodal pieces layered on top:

- audio extraction via FFmpeg to mono 16 kHz WAV
- local-first speech transcription via `faster-whisper` (or `whisper.cpp` optional)
- timeline merge linking transcript segments to selected frames by timestamp
- standardized package outputs consumed consistently by all AI agents

## Related files

- `manifest.yaml` — machine-readable skill metadata
- `SKILL.md` — AI entrypoint and operating rules
- `rules/` — safety, scope, naming, and data handling rules
- `workflows/` — packaging sequence and artifact review flow
- `references/output-schema.md` — canonical artifact contract
