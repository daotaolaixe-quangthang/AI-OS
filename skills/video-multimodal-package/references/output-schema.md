# Output Schema — video-multimodal-package

All packaged outputs from this skill must conform to this schema.

---

## Output Folder Layout

```text
<output>/<video_stem>/
├── package.json
├── summary.md
├── timeline.json
├── transcript.json
├── transcript.srt
├── frames/
│   ├── frame_0001_t0000012500ms.jpg
│   └── ...
└── artifacts/
    ├── report.json
    └── preview.html   # optional
```

This package directory is the unit another AI agent should consume.

---

## `package.json`

**Filename:** `package.json`

Purpose:
- top-level artifact manifest
- package health and warnings
- relative paths to the rest of the package

Required fields:

```json
{
  "schema_version": "1.0.0",
  "source": {
    "video_path": "E:/Videos/demo.mp4",
    "file_name": "demo.mp4",
    "duration_seconds": 128.4,
    "size_bytes": 24855123,
    "has_audio": true,
    "width": 1920,
    "height": 1080
  },
  "processing": {
    "mode": "balanced",
    "frame_cap": 16,
    "frames_selected": 12,
    "transcript_backend": "faster-whisper",
    "language": "vi",
    "warnings": []
  },
  "outputs": {
    "summary_md": "summary.md",
    "timeline_json": "timeline.json",
    "transcript_json": "transcript.json",
    "transcript_srt": "transcript.srt",
    "frames_dir": "frames",
    "report_json": "artifacts/report.json"
  }
}
```

Notes:
- paths inside JSON must be relative package paths
- `warnings` may contain values such as `no_audio_track`, `no_speech_detected`, `sparse_frame_selection`, `transcript_backend_unavailable`

---

## `summary.md`

**Filename:** `summary.md`

Required section order:

```markdown
# Video Package Summary — <video name>

## Video Metadata
## Packaging Mode
## Transcript Summary
## Timeline Checkpoints
## Selected Frames
## Warnings and Gaps
```

Purpose:
- give a human or AI agent a fast overview before loading structured JSON or images

---

## `timeline.json`

**Filename:** `timeline.json`

Purpose:
- primary structured reasoning artifact
- links transcript segments to selected frames by time

Required structure:

```json
{
  "schema_version": "1.0.0",
  "segments": [
    {
      "id": "seg_0001",
      "start_sec": 12.5,
      "end_sec": 18.9,
      "transcript_text": "Open the settings panel from the toolbar.",
      "frame_refs": [
        "frames/frame_0003_t0000012500ms.jpg"
      ],
      "selection_reason": [
        "bucket_best",
        "scene_change",
        "sharp"
      ],
      "confidence": 0.92
    }
  ]
}
```

Notes:
- `segments` may be empty for silent media
- `frame_refs` may be empty for sparse or degraded frame extraction, but should normally point to one or more nearby representative frames

---

## `transcript.json`

**Filename:** `transcript.json`

Purpose:
- canonical machine-readable transcript

Required structure:

```json
{
  "schema_version": "1.0.0",
  "language": "vi",
  "segments": [
    {
      "id": "seg_0001",
      "start_sec": 12.5,
      "end_sec": 18.9,
      "text": "Mở phần cài đặt từ thanh công cụ.",
      "confidence": 0.92
    }
  ]
}
```

Silent media example:

```json
{
  "schema_version": "1.0.0",
  "language": "unknown",
  "segments": []
}
```

---

## `transcript.srt`

**Filename:** `transcript.srt`

Purpose:
- subtitle-friendly export of the transcript

If no speech is detected, the file may be empty or omitted only if `package.json.processing.warnings` explains why. Preferred behavior is to emit an empty but valid companion transcript structure and explain the state in `summary.md`.

---

## `frames/`

**Directory:** `frames/`

Purpose:
- selected representative frames only
- not a raw full-frame dump

Naming rule:

```text
frame_0001_t0000012500ms.jpg
```

Rules:
- rank must be zero-padded
- timestamp must be milliseconds from video start
- final count must respect the selected mode cap

---

## `artifacts/report.json`

**Filename:** `artifacts/report.json`

Purpose:
- processing stats, diagnostic metadata, and degradation information for maintainers

Recommended fields:
- candidate frame count
- blurred frames removed
- duplicates removed
- final selected frame count
- transcript backend used
- any recoverable warnings

---

## Optional Preview Artifact

**Filename:** `artifacts/preview.html`

This file is optional and for human review only.
It is not a primary reasoning artifact for agents.
