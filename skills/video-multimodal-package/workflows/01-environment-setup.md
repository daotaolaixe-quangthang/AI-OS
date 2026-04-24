# Workflow 01 — Environment Setup
# video-multimodal-package

> Run this once per machine before implementing or running the packaging pipeline.

---

## Step 1 — Verify Core Prerequisites

Check the minimum local toolchain:

```powershell
# Windows
python --version
ffmpeg -version
```

```bash
# Linux
python3 --version
ffmpeg -version
```

Expected baseline:
- Python 3.10+
- FFmpeg available on PATH

---

## Step 2 — Install Python Package Dependencies

### Frame-selection pipeline

```powershell
pip install opencv-python numpy Pillow imagehash
```

Confirmed working versions on Python 3.13 / Windows:

| Package | Confirmed version |
|---------|-------------------|
| `opencv-python` | 4.13.0.92 |
| `numpy` | 2.4.4 |
| `Pillow` | 11.2.1 |
| `ImageHash` | 4.3.2 |

### Transcript backend (local, CPU-only)

```powershell
pip install faster-whisper
```

This single command installs all required transitive dependencies:

| Package | Confirmed version |
|---------|-------------------|
| `faster-whisper` | 1.2.1 |
| `ctranslate2` | 4.7.1 |
| `onnxruntime` | 1.25.0 |
| `tokenizers` | 0.22.2 |
| `av` | 17.0.1 |
| `huggingface-hub` | 0.33.0 |

> **CPU-only note**: The pipeline uses `device="cpu"` and `compute_type="int8"` — no GPU required. Transcription on CPU is slower but fully functional.

> **Windows HuggingFace symlink warning**: On Windows without Developer Mode enabled, `huggingface-hub` may print a warning about symlinks being disabled. This is non-fatal — the model cache still works in degraded (copy) mode. The Whisper model is downloaded on first use and cached locally in `~/.cache/huggingface/`.

### Verify all imports

```powershell
python -c "import cv2, numpy, imagehash; from PIL import Image; print('frame deps OK')"
python -c "import faster_whisper; print('faster-whisper OK')"
```

**Faster alternative — use the built-in self-check script:**

```powershell
python scripts/check_env.py
```

This script checks every dependency and prints a PASS/FAIL summary with actionable install commands for anything missing.

If the frame-selection imports fail, the pipeline cannot score, deduplicate, or hash frames.  
If the transcript backend import fails, the packaging script reports `transcript_backend_unavailable` in `package.json.processing.warnings` and emits an empty transcript rather than silently corrupting output.

---

## Step 3 — Verify Optional Transcript Backend

The `faster-whisper` backend (installed above) is the recommended default. No additional setup is needed after `pip install faster-whisper`.

Optional backend:
- `whisper.cpp` — a binary-based alternative; see `references/transcription-backends.md` for configuration.

If the import fails after installation:

```powershell
python -c "import faster_whisper; print('faster-whisper OK')"
```

Re-run the pip install command from Step 2 to restore the backend.

---

## Step 4 — Understand Output Placement

Final artifacts must be written to a user-controlled output directory, for example:

```text
<project_root>/artifacts/<video_stem>/
```

Do not plan to write generated output into:

```text
AI-OS/skills/video-multimodal-package/
```

---

## Step 5 — Confirm Expected Packaging Modes

The skill contract assumes these modes:

| Mode | Intent | Frame cap |
|------|--------|----------:|
| `fast` | fastest low-cost package | 8 |
| `balanced` | default for most videos | 16 |
| `detail` | more timeline coverage | 32 |

If a future execution script cannot honor these caps, it should fail clearly rather than emit a misleading package.

---

## Success Indicators

Environment setup is considered complete when:
- Python is available
- FFmpeg is available
- frame-selection Python dependencies are available
- at least one transcript backend path is understood (installed now or documented as pending)
- output location policy is clear
- mode caps are understood before implementation

---

## Checklist

- [ ] Python 3.10+ available
- [ ] FFmpeg available on PATH
- [ ] Frame-selection Python dependencies available (`opencv-python`, `numpy`, `Pillow`, `ImageHash`)
- [ ] Preferred transcript backend chosen (`faster-whisper` or `whisper.cpp`)
- [ ] Output directory policy understood
- [ ] Frame-cap policy understood
