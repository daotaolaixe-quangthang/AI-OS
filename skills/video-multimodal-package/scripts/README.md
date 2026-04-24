# Scripts — video-multimodal-package

This folder contains the deterministic execution layer for the video packaging skill.

## Entrypoints

- `check_env.py` — pre-flight self-check; run first to verify all deps are ready
- `package_video.py` — full packaging orchestrator
- `extract_audio.py` — extract mono 16k WAV audio from a local video
- `transcribe_audio.py` — normalize speech-to-text output from supported backends
- `merge_timeline.py` — build timeline, package manifest, summary, and report artifacts

## Typical usage

```text
# Verify environment first
python scripts/check_env.py

# Then run the pipeline
python scripts/package_video.py --input <video.mp4> --mode balanced --output <output-dir>
```

## Important behavior

- keep processing local by default
- write final artifacts outside the skill folder
- enforce frame caps by mode
- treat transcript output as potentially sensitive

## Backend notes

- preferred transcript backend: `faster-whisper`
- optional transcript backend: `whisper.cpp`
- FFmpeg is required for probing media and extracting audio or frames
