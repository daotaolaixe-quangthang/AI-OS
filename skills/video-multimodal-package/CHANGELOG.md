# CHANGELOG -- video-multimodal-package

## [0.1.3] - 2026-04-24

- Fixed frame filename ms padding mismatch: all doc examples in `references/output-schema.md`, `rules/naming.md`, `rules/safety.md`, and `README.md` used 9-digit ms padding (`t000012500ms`) while the code emits 10-digit padding (`t0000012500ms`, `:010d`). Updated all examples to the correct 10-digit form to match the implementation.

## [0.1.2] - 2026-04-24

- Fixed CRITICAL bug in `package_video.py`: `_reset_output_dir` previously ignored `overwrite=False` and always deleted the output directory. Now raises `FileExistsError` when `--no-overwrite` is set and the target exists.
- Fixed `merge_timeline.py`: timeline segment `id` could be `None` when receiving an external transcript without `id` fields. Now falls back to `seg_{N:04d}` format.
- Fixed `references/output-schema.md`: `package.json` source object was missing `width` and `height` fields that `probe_video()` always emits.
- Fixed `tests/smoke.py`: `install.sh` was not included in the required-files check. Added.

## [0.1.1] - 2026-04-24

- Fixed `transcription-backends.md` normalized segment contract: `language` is a top-level transcript field, not per-segment, correcting a doc/code inconsistency.
- Fixed `README.md` "implementation direction" section to reflect scripts already exist (removed future-tense language).
- Fixed `install.sh` `copy_skill` to strip `__pycache__` and `.pyc` files from installed targets — previously compiled bytecode was copied to all AI agent destinations.
- Fixed `package_video.py` backend exception suppression: expanded the unavailability check to include `"not found"`, `WHISPER_CPP_BIN`, and `WHISPER_CPP_MODEL` message patterns so legitimate runtime errors are not accidentally swallowed.
- Fixed `package_video.py` `_reset_output_dir` to warn on stderr when an existing output package is replaced, preventing silent data loss on reruns.
- Added `--no-overwrite` CLI flag to `package_video.py` for callers who want to fail instead of silently replacing an existing package.
- Fixed `check_env.py` Windows symlink note variable name (`import_module_ok` → `faster_whisper_ok`) — cosmetic clarity fix.
- Expanded `evals/evals.json` from 3 to 6 cases: added negative (subtitle burn-in), edge case (very short video with sparse frames), and edge case (backend missing with graceful degradation).
- Increased `build_summary_markdown` timeline checkpoint cap from 8 to 10 segments and added inline comment explaining the budget rationale.

## [0.1.0] - 2026-04-23

- Scaffolded the AI-OS skill and completed the reasoning layer: manifest, rules, workflows, references, and skill entrypoint.
- Added deterministic packaging scripts for video probing, representative frame selection, audio extraction, transcription, timeline merge, summary generation, and report output.
- Added agent adapters, summary template, smoke test, eval cases, and example usage.
- Fixed pipeline consistency issues including stale output cleanup on reruns, preview asset path resolution, transcript backend degradation behavior, and backend language normalization.
- Promoted the skill to stable, aligned release docs, and updated registry tooling to generate JSON plus YAML mirror indexes from the same source.


- Fixed `transcription-backends.md` normalized segment contract: `language` is a top-level transcript field, not per-segment, correcting a doc/code inconsistency.
- Fixed `README.md` "implementation direction" section to reflect scripts already exist (removed future-tense language).
- Fixed `install.sh` `copy_skill` to strip `__pycache__` and `.pyc` files from installed targets — previously compiled bytecode was copied to all AI agent destinations.
- Fixed `package_video.py` backend exception suppression: expanded the unavailability check to include `"not found"`, `WHISPER_CPP_BIN`, and `WHISPER_CPP_MODEL` message patterns so legitimate runtime errors are not accidentally swallowed.
- Fixed `package_video.py` `_reset_output_dir` to warn on stderr when an existing output package is replaced, preventing silent data loss on reruns.
- Added `--no-overwrite` CLI flag to `package_video.py` for callers who want to fail instead of silently replacing an existing package.
- Fixed `check_env.py` Windows symlink note variable name (`import_module_ok` → `faster_whisper_ok`) — cosmetic clarity fix.
- Expanded `evals/evals.json` from 3 to 6 cases: added negative (subtitle burn-in), edge case (very short video with sparse frames), and edge case (backend missing with graceful degradation).
- Increased `build_summary_markdown` timeline checkpoint cap from 8 to 10 segments and added inline comment explaining the budget rationale.

## [0.1.0] - 2026-04-23

- Scaffolded the AI-OS skill and completed the reasoning layer: manifest, rules, workflows, references, and skill entrypoint.
- Added deterministic packaging scripts for video probing, representative frame selection, audio extraction, transcription, timeline merge, summary generation, and report output.
- Added agent adapters, summary template, smoke test, eval cases, and example usage.
- Fixed pipeline consistency issues including stale output cleanup on reruns, preview asset path resolution, transcript backend degradation behavior, and backend language normalization.
- Promoted the skill to stable, aligned release docs, and updated registry tooling to generate JSON plus YAML mirror indexes from the same source.
