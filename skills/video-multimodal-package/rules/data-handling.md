# Data Handling Rules — video-multimodal-package

## Sensitive Artifact Classes

| Artifact | Default handling |
|----------|------------------|
| Source video | Keep local, do not upload by default |
| Extracted audio | Treat as sensitive transient data |
| Transcript outputs | Treat as sensitive text; may contain PII or secrets |
| Timeline/context JSON | Treat as sensitive derived analysis |
| Selected frames | Review before sharing; may expose UI or private content |
| Preview HTML | Local-only convenience artifact |

---

## Storage Guidance

Write final artifacts to a user-controlled output directory.
Do not write user content into the installed skill folder.

If temporary files are created by the execution layer later, they should live under the selected output root and be removable without touching the source video.

---

## Sharing Guidance

Before sharing a package outside the local project:
- review transcript text for secrets or private speech
- review selected frames for private UI states or exposed credentials
- consider whether original source paths in `package.json` should be redacted

---

## Git Guidance

Do not assume generated transcript or frame artifacts are safe to commit.

By default, keep these package outputs out of version control unless the user explicitly wants them tracked and has reviewed the contents.

---

## Cloud Restriction

Do not switch to a cloud transcription service as a silent fallback.

If the preferred local backend is missing or failing, report the issue clearly and let the user choose whether to install a local backend or opt into a remote service.
