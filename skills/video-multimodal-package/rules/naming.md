# Naming Conventions — video-multimodal-package

## Package Folder

Each packaged video lives in its own folder:

```text
<output>/<video_stem>/
```

Use the source video stem as the folder name unless a future execution script documents another deterministic naming rule.

---

## Core Artifact Filenames

The final package uses these filenames exactly:

```text
package.json
summary.md
timeline.json
transcript.json
transcript.srt
artifacts/report.json
artifacts/preview.html   # optional
```

---

## Frame Filenames

Selected frames must use deterministic filenames with rank and timestamp:

```text
frames/frame_0001_t0000012500ms.jpg
frames/frame_0002_t0000045000ms.jpg
```

Rules:
- rank is 4 digits, zero-padded
- timestamp is milliseconds from video start, zero-padded
- extension is image format chosen by the execution layer, default `.jpg`

---

## Timeline Segment IDs

Timeline segments use zero-padded IDs:

```text
seg_0001
seg_0002
seg_0003
```

These IDs should be stable within the generated `timeline.json` and `transcript.json`.

---

## Summary Section Order

`summary.md` must keep these sections in order:
1. `# Video Package Summary — <video name>`
2. `## Video Metadata`
3. `## Packaging Mode`
4. `## Transcript Summary`
5. `## Timeline Checkpoints`
6. `## Selected Frames`
7. `## Warnings and Gaps`

---

## Relative Paths Inside JSON

Artifact references stored inside `package.json` or `timeline.json` must be relative package paths, for example:

```json
{
  "summary_md": "summary.md",
  "timeline_json": "timeline.json",
  "frames_dir": "frames",
  "frame_refs": ["frames/frame_0003_t0000012500ms.jpg"]
}
```

Use forward-slash-style relative paths in JSON for portability across agents.
