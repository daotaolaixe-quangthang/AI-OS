# Safety Rules — video-multimodal-package

## RULE S-01 — Local-First Processing Is Mandatory by Default

Process video, audio, frames, and transcripts locally unless the user explicitly requests a remote or cloud service.

Do not silently upload media, transcripts, or derived artifacts to third-party APIs.

---

## RULE S-02 — Frame Caps Are Hard Budget Limits

Representative-frame caps exist to control token spend and avoid noisy context.

| Mode | Hard cap |
|------|---------:|
| `fast` | 8 |
| `balanced` | 16 |
| `detail` | 32 |

Do not exceed these caps by default. If a future implementation supports overrides, anything above the documented cap must require explicit user approval.

---

## RULE S-03 — Sensitive Audio and Transcript Data Must Be Assumed

Spoken audio may contain secrets, credentials, names, internal URLs, meeting content, or other sensitive information.

Treat the following as sensitive by default:
- source video files
- extracted audio files
- transcript outputs
- merged timeline/context files

Before sharing artifacts outside the local workspace, review `rules/data-handling.md`.

---

## RULE S-04 — Never Modify the Source Video

This skill packages understanding artifacts only.

It must not:
- alter the source MP4
- trim or rewrite the input media
- burn subtitles into the input
- overwrite the original file in place

All outputs are derived artifacts written to a separate output directory.

---

## RULE S-05 — Output Location Must Stay Outside the Skill Folder

Final package output belongs in the working project or a user-selected output folder, not inside:

```text
AI-OS/skills/video-multimodal-package/
```

This keeps the skill self-contained and prevents generated artifacts from polluting the installed skill.

---

## RULE S-06 — Deterministic Artifact Naming Is Required

Once an output package is created, filenames and relative paths must follow `rules/naming.md` and `references/output-schema.md` exactly.

Do not invent alternate filenames ad hoc. Agents rely on deterministic names such as:
- `package.json`
- `timeline.json`
- `transcript.json`
- `frames/frame_0001_t0000012500ms.jpg`

---

## RULE S-07 — Preview Artifacts Are Secondary

Optional preview files such as `artifacts/preview.html` are for human review only.

The authoritative reasoning artifacts are:
- `package.json`
- `summary.md`
- `timeline.json`
- `transcript.json`
- `frames/`
