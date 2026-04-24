# Troubleshooting — video-multimodal-package

## FFmpeg Not Found

Symptoms:
- `ffmpeg` command fails
- audio extraction or frame extraction cannot start

Expected resolution:
- install FFmpeg
- ensure it is available on PATH
- rerun environment checks from `workflows/01-environment-setup.md`

---

## Transcript Backend Missing

Symptoms:
- local transcript step cannot start
- import or executable check fails for `faster-whisper` or `whisper.cpp`

Expected resolution:
- install the selected local backend
- do not silently switch to a cloud service
- report the missing dependency clearly in warnings or logs

---

## No Audio Track or No Speech Detected

Symptoms:
- transcript output is empty
- summary reports no speech

Expected behavior:
- package still exists
- transcript structure remains valid
- warnings explain the condition

This is not automatically a failure.

---

## Very Few Frames Selected

Symptoms:
- selected frame count is much lower than the mode cap

Possible reasons:
- the video is visually static
- blur filtering removed many candidates
- deduplication removed near-identical frames
- source video is very short

Expected behavior:
- keep the smaller set
- report sparsity clearly instead of inventing filler frames

---

## Timeline Does Not Feel Aligned

Symptoms:
- transcript text and nearby frame references seem loosely matched

Possible reasons:
- frame timestamps are sparse relative to speech density
- transcript segmentation is coarse
- scene boundaries do not line up with spoken changes

Expected resolution:
- use `detail` mode for better temporal coverage
- review whether the transcript backend is segmenting too coarsely
- keep alignment logic deterministic and document its limitations

---

## Package Is Incomplete

Symptoms:
- `package.json` missing
- `timeline.json` missing
- artifact paths in JSON do not resolve

Expected resolution:
- treat the package as invalid
- rebuild using the canonical workflow in `workflows/02-package-video.md`
- do not hand an incomplete package to another agent as if it were valid
