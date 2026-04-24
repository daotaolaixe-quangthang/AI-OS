# Workflow 04 — Cleanup
# video-multimodal-package

> Run this after packaging work completes or is interrupted.

---

## Cleanup Goal

Preserve final artifacts while removing unnecessary intermediates.

This skill should keep:
- final package outputs
- explicit warnings and reports
- selected representative frames
- transcript outputs required by the contract

This skill should avoid leaving behind uncontrolled temporary data during packaging runs.

---

## What to Keep

Keep the final package structure intact:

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

---

## What to Remove Later

When deterministic scripts are added, cleanup should remove optional intermediates such as:
- temporary raw frame dumps
- temporary extracted audio wav files if not needed after transcription
- scratch candidate lists
- transient preview build assets

Never remove the source video as part of cleanup.

---

## Failure Cleanup Rule

If packaging fails partway through:
- preserve logs or report metadata that explain the failure
- avoid leaving a misleading half-complete package without warnings
- either clean incomplete transient files or clearly mark the package as incomplete

---

## Checklist

- [ ] Final package artifacts preserved
- [ ] Source video untouched
- [ ] Temporary intermediates removed or documented
- [ ] No outputs written into the skill folder
- [ ] Failure states clearly reported if packaging did not finish
