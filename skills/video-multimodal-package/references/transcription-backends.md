# Transcription Backends — video-multimodal-package

This skill is designed around local-first speech transcription.

---

## Preferred Backend

### `faster-whisper`

Use `faster-whisper` as the preferred default backend.

Why it is preferred:
- local-first
- Python-friendly integration
- timestamped segment output
- practical balance of quality and implementation simplicity

---

## Optional Backend

### `whisper.cpp`

`whisper.cpp` is a valid optional backend when a lighter local runtime or binary-driven workflow is preferred.

Use the same normalized transcript schema regardless of backend.

---

## Normalized Segment Contract

Backends may differ internally, but the final transcript artifact must normalize to this top-level shape:

```json
{
  "schema_version": "1.0.0",
  "language": "<detected or hinted language>",
  "segments": [
    {
      "id": "seg_0001",
      "start_sec": 12.5,
      "end_sec": 18.9,
      "text": "...",
      "confidence": 0.92
    }
  ]
}
```

Fields per segment: `id`, `start_sec`, `end_sec`, `text`, `confidence`.
The `language` field lives at the top-level transcript object, not per segment.

This prevents backend-specific details from leaking into the package contract.

---

## Cloud Services

Cloud transcription is not part of the default workflow.

Do not use a remote service as a silent fallback.
If local transcription is unavailable, report the missing dependency and let the user decide whether to install a local backend or explicitly opt into a remote service.

---

## Silent and No-Audio Cases

If the source video has no audio track or no detected speech:
- still emit the package structure
- write an empty transcript segment list
- record the condition in warnings
- note it in `summary.md`

---

## Language Handling

The execution layer may support:
- explicit language hint from the user
- automatic language detection

Regardless of the path used, the final language value should be recorded in:
- `package.json.processing.language`
- `transcript.json.language`
