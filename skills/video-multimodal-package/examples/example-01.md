# Example 01 -- video-multimodal-package

## Use Case

A user has a local MP4 product walkthrough and wants to hand it to multiple coding agents without making each agent inspect the raw video directly.
The goal is to create one compact package with representative frames, transcript, and merged timeline context.

## Invocation

```text
/video-multimodal-package package this local MP4 into a reusable agent-readable bundle
```

## Expected Output

The agent should produce or describe a package folder like:

```text
<output>/<video_stem>/
├── package.json
├── summary.md
├── timeline.json
├── transcript.json
├── transcript.srt
├── frames/
└── artifacts/
    └── report.json
```

Key expectations:
- `balanced` mode is the default unless the user asks for another mode
- frame count stays within the hard cap for the selected mode
- `package.json` points to all artifacts using relative paths
- `summary.md` gives the fast overview
- `timeline.json` links transcript segments to nearby representative frames
- silent or degraded transcription cases still produce a valid package with warnings
