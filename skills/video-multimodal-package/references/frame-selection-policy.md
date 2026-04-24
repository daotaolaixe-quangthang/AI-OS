# Frame Selection Policy — video-multimodal-package

This document defines how representative frames should be selected without wasting tokens or flooding an AI agent with redundant images.

---

## Core Principle

Do not send dense raw frame dumps to an agent.

The packaging pipeline should:
1. extract candidate frames
2. remove blurry frames
3. remove near-duplicates
4. score remaining candidates
5. enforce timeline coverage
6. stop at a hard cap

---

## Mode Caps

| Mode | Hard cap | Intended use |
|------|---------:|--------------|
| `fast` | 8 | quickest affordable understanding |
| `balanced` | 16 | default for most videos |
| `detail` | 32 | tutorials, walkthroughs, and higher timeline fidelity |

These are hard limits, not suggestions.

---

## Selection Strategy

### Do not use pure top-N scoring

Pure aesthetic top-N selection can overfit to a single visually attractive segment and miss the rest of the timeline.

### Required strategy

1. Generate candidate frames using scene detection or low-frequency sampling.
2. Remove blurred candidates.
3. Remove near-duplicate candidates.
4. Score remaining candidates for technical quality.
5. Split the video timeline into temporal buckets.
6. Select the best candidate from each bucket first.
7. If capacity remains, fill with the highest-quality unselected candidates.
8. Stop at the mode hard cap.

This preserves both quality and timeline coverage.

---

## Threshold Guidance

Initial defaults may follow the proven FfmpegTool baseline:
- blur threshold around `80`
- duplicate similarity threshold around `0.70`
- scene threshold around `27.0`

The execution layer may refine these per mode, but must document the actual values in `artifacts/report.json`.

---

## Sparse Content Rule

If a video legitimately yields fewer representative frames than the cap after filtering:
- keep the lower count
- add a warning if the result is unusually sparse
- do not fabricate filler frames

---

## Long Video Rule

Longer videos should still obey the hard cap.

If more temporal coverage is needed, select the `detail` mode rather than bypassing the cap.

---

## Output Expectations

Each selected frame should carry:
- deterministic filename with timestamp
- a relative path under `frames/`
- a selection reason recorded in `timeline.json` or `artifacts/report.json`

Typical reasons include:
- `scene_change`
- `bucket_best`
- `sharp`
- `high_score`
- `fallback_sampling`
