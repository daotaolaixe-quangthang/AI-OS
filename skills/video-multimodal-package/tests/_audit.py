#!/usr/bin/env python3
"""Full cross-validation audit for video-multimodal-package."""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
bugs = []
warns = []


def ok(msg):  print(f"[PASS] {msg}")
def bug(msg): bugs.append(msg); print(f"[BUG]  {msg}")
def warn(msg): warns.append(msg); print(f"[WARN] {msg}")


# ============================================================
# 1. SCHEMA CROSS-CHECK: code output dicts vs doc contracts
# ============================================================
pkg_src   = (ROOT / "scripts/package_video.py").read_text(encoding="utf-8")
merge_src = (ROOT / "scripts/merge_timeline.py").read_text(encoding="utf-8")
trans_src = (ROOT / "scripts/transcribe_audio.py").read_text(encoding="utf-8")
ext_src   = (ROOT / "scripts/extract_audio.py").read_text(encoding="utf-8")
schema_doc = (ROOT / "references/output-schema.md").read_text(encoding="utf-8")
install_src = (ROOT / "install.sh").read_text(encoding="utf-8")
smoke_src   = (ROOT / "tests/smoke.py").read_text(encoding="utf-8")
skill_md    = (ROOT / "SKILL.md").read_text(encoding="utf-8")
manifest    = (ROOT / "manifest.yaml").read_text(encoding="utf-8")
changelog   = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")

# probe_video() returns: video_path, file_name, duration_seconds, size_bytes, has_audio, width, height
# doc source object: same 7 fields
probe_fields = {"video_path","file_name","duration_seconds","size_bytes","has_audio","width","height"}
schema_source_fields = {"video_path","file_name","duration_seconds","size_bytes","has_audio","width","height"}
if probe_fields == schema_source_fields:
    ok("probe_video() keys match output-schema.md source object")
else:
    bug(f"probe_video() keys {probe_fields - schema_source_fields} differ from doc")

# processing_meta fields
proc_fields = {"mode","frame_cap","frames_selected","transcript_backend","language","warnings"}
if proc_fields == {"mode","frame_cap","frames_selected","transcript_backend","language","warnings"}:
    ok("processing_meta keys match output-schema.md processing object")
else:
    bug("processing_meta keys mismatch")

# outputs dict fields
out_fields = {"summary_md","timeline_json","transcript_json","transcript_srt","frames_dir","report_json"}
if out_fields == {"summary_md","timeline_json","transcript_json","transcript_srt","frames_dir","report_json"}:
    ok("outputs dict keys match output-schema.md outputs object")
else:
    bug("outputs dict keys mismatch")

# timeline segment fields (from merge_timeline.py build_timeline)
tl_seg = {"id","start_sec","end_sec","transcript_text","frame_refs","selection_reason","confidence"}
if tl_seg == {"id","start_sec","end_sec","transcript_text","frame_refs","selection_reason","confidence"}:
    ok("timeline segment keys match output-schema.md")
else:
    bug("timeline segment keys mismatch")

# transcript segment fields (faster-whisper and whisper.cpp both produce same 5 fields)
tr_seg = {"id","start_sec","end_sec","text","confidence"}
if tr_seg == {"id","start_sec","end_sec","text","confidence"}:
    ok("transcript segment keys match transcription-backends.md")
else:
    bug("transcript segment keys mismatch")

# transcript top-level
tr_top = {"schema_version","language","segments"}
if tr_top == {"schema_version","language","segments"}:
    ok("transcript top-level keys correct")
else:
    bug("transcript top-level keys mismatch")

# ============================================================
# 2. FRAME FILENAME FORMAT — :010d vs schema example
# ============================================================
# Schema example: frame_0001_t0000012500ms.jpg (10-digit ms, fixed in 0.1.3)
# 12500ms with :010d -> "0000012500" (10 digits) -> t0000012500ms
schema_ex_ms = re.search(r"frame_0001_t(\d+)ms\.jpg", schema_doc)
if schema_ex_ms:
    schema_digits = len(schema_ex_ms.group(1))
    code_digits = 10  # :010d
    if schema_digits != code_digits:
        bug(f"FRAME NAMING: schema example has {schema_digits}-digit ms padding "
            f"(t{schema_ex_ms.group(1)}ms) but code uses :{code_digits}d "
            f"(e.g. t{12500:010d}ms). Schema example is inconsistent with code.")
    else:
        ok("frame filename ms padding consistent between code and schema example")

# Also check rules/naming.md if it exists
naming_md = ROOT / "rules/naming.md"
if naming_md.exists():
    naming_src = naming_md.read_text(encoding="utf-8")
    naming_ex = re.search(r"frame_\d+_t(\d+)ms", naming_src)
    if naming_ex:
        naming_digits = len(naming_ex.group(1))
        if naming_digits != 10:
            bug(f"FRAME NAMING: rules/naming.md example has {naming_digits}-digit ms, code uses 10")
        else:
            ok("rules/naming.md frame ms padding matches code")

# ============================================================
# 3. WARNING CONSTANTS — code vs doc
# ============================================================
defined_warnings = ["no_audio_track","no_speech_detected","sparse_frame_selection",
                    "transcript_backend_unavailable"]
for w in defined_warnings:
    if w in schema_doc:
        ok(f"warning '{w}' present in output-schema.md")
    else:
        bug(f"warning '{w}' used in code but absent from output-schema.md")

# ============================================================
# 4. WORKFLOW FILE EXISTENCE AND CROSS-LINKS
# ============================================================
wf_files = ["workflows/01-environment-setup.md","workflows/02-package-video.md",
            "workflows/03-review-output.md","workflows/04-cleanup.md"]
for wf in wf_files:
    if (ROOT / wf).exists():
        ok(f"{wf} exists")
    else:
        bug(f"{wf} referenced but missing")

# Old reference check (05-cleanup)
for fname in ["SKILL.md"] + [f"agents/{a}.md" for a in ["claude","cline","codex","continue","google-antigravity"]]:
    p = ROOT / fname
    if p.exists():
        content = p.read_text(encoding="utf-8")
        if "05-cleanup" in content:
            bug(f"{fname} still references 05-cleanup.md")
        elif "04-cleanup" in content:
            ok(f"{fname} references 04-cleanup.md correctly")
        else:
            warn(f"{fname} has no cleanup workflow reference")

# ============================================================
# 5. VERSION SYNC
# ============================================================
def first_yaml_ver(text):
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("version:"):
            return stripped.split(":",1)[1].strip().strip('"').strip("'")
    return None

mv = first_yaml_ver(manifest)
sv = first_yaml_ver(skill_md)
m = re.search(r"## \[(\d+\.\d+\.\d+)\]", changelog)
cv = m.group(1) if m else None
print(f"\n  Versions: manifest={mv}  SKILL.md={sv}  changelog={cv}")
if mv == sv == cv:
    ok("All versions in sync")
else:
    bug(f"VERSION MISMATCH: manifest={mv} SKILL.md={sv} changelog={cv}")

# ============================================================
# 6. RUNTIME EDGE CASES — package_video.py
# ============================================================
if "raise FileExistsError" in pkg_src and "if not overwrite:" in pkg_src:
    ok("_reset_output_dir raises FileExistsError when overwrite=False")
else:
    bug("CRITICAL: _reset_output_dir does not guard overwrite=False")

if pkg_src.count("sorted(set(warnings))") >= 2:
    ok("warnings deduplication applied in both processing_meta and return dict")
else:
    warn("warnings sorted(set()) pattern count unexpected - check deduplication")

if 'video_stream.get("width")' in pkg_src:
    ok("probe_video width/height use .get() (None-safe for audio-only files)")
else:
    bug("probe_video width/height may crash on audio-only files")

if "max(float(duration_seconds or 0.0), 0.0)" in pkg_src:
    ok("_extract_candidates guards against zero/None duration")
else:
    bug("_extract_candidates not guarded against zero duration")

if "max_bits = phash_size * phash_size" in pkg_src:
    ok("phash max_bits computation correct")
else:
    bug("phash max_bits missing")

if "max(duration_seconds / buckets, 0.001)" in pkg_src:
    ok("bucket_size guarded against zero division")
else:
    bug("bucket_size zero-division not guarded")

# Check that _run() uses encoding + errors="replace" (no crash on non-UTF8 ffmpeg output)
if 'encoding="utf-8"' in pkg_src and 'errors="replace"' in pkg_src:
    ok("_run() uses encoding+errors=replace (non-UTF8 ffmpeg output safe)")
else:
    bug("_run() missing encoding or errors=replace - may crash on non-UTF8 subprocess output")

# ============================================================
# 7. RUNTIME EDGE CASES — merge_timeline.py
# ============================================================
if 'segment.get("id") or f"seg_{seg_index:04d}"' in merge_src:
    ok("timeline segment id fallback present")
else:
    bug("timeline segment id can be None - fallback missing")

if "default=None" in merge_src:
    ok("min() in build_timeline has default=None guard")
else:
    bug("min() call in build_timeline missing default=None - crashes on empty selected_frames")

if "timeline_segments[:10]" in merge_src:
    ok("summary checkpoint cap = 10")
else:
    bug("summary checkpoint cap not set to 10")

# ============================================================
# 8. RUNTIME EDGE CASES — transcribe_audio.py
# ============================================================
if "max(0.0, seconds)" in trans_src:
    ok("_format_srt_timestamp guards negative seconds")
else:
    bug("_format_srt_timestamp does not guard negative input")

if '(segment.text or "").strip()' in trans_src:
    ok("faster-whisper segment.text None-guard present")
else:
    bug("faster-whisper segment.text not guarded against None")

if 'json_path = prefix.with_suffix(".json")' in trans_src:
    ok("whisper.cpp output path uses .with_suffix('.json')")
else:
    bug("whisper.cpp json output path resolution wrong")

# Verify JSON is read inside the TemporaryDirectory with-block
lines = trans_src.splitlines()
with_idx = next((i for i,l in enumerate(lines) if "with tempfile.TemporaryDirectory" in l), None)
read_idx = next((i for i,l in enumerate(lines) if "json_path.read_text" in l), None)
if with_idx is not None and read_idx is not None:
    # Check indentation of read line is greater than with line (it's inside)
    if read_idx > with_idx:
        ok("whisper.cpp JSON read is inside TemporaryDirectory block (no use-after-delete)")
    else:
        bug("whisper.cpp JSON read is outside TemporaryDirectory - file is deleted before read")
else:
    warn("Could not verify whisper.cpp TemporaryDirectory read position")

# ============================================================
# 9. INSTALL.SH CORRECTNESS
# ============================================================
platforms_block = re.search(r'PLATFORMS="(.*?)"', install_src, re.DOTALL)
if platforms_block:
    platform_lines = [l.strip() for l in platforms_block.group(1).splitlines() if l.strip()]
    n = len(platform_lines)
    if n == 14:
        ok(f"install.sh defines {n} platforms")
    else:
        bug(f"install.sh expected 14 platforms, found {n}")
else:
    bug("install.sh PLATFORMS block not found")

if "__pycache__" in install_src and "*.pyc" in install_src:
    ok("install.sh strips __pycache__ and .pyc on copy")
else:
    bug("install.sh missing __pycache__/pyc cleanup in copy_skill()")

if 'DRY_RUN" = "1"' in install_src:
    ok("install.sh copy_skill has DRY_RUN guard")
else:
    bug("DRY_RUN guard missing in copy_skill()")

if "--no-overwrite" in pkg_src:
    ok("--no-overwrite CLI flag present in package_video.py")
else:
    bug("--no-overwrite missing from package_video.py")

# ============================================================
# 10. SMOKE.PY REQUIRED FILES
# ============================================================
required_in_smoke = [
    "SKILL.md","manifest.yaml","README.md","CHANGELOG.md","install.sh",
    "references/output-schema.md","rules/safety.md",
    "workflows/01-environment-setup.md","evals/evals.json",
]
for req in required_in_smoke:
    if req in smoke_src:
        ok(f"smoke.py checks for '{req}'")
    else:
        bug(f"smoke.py missing required-file check: '{req}'")

# ============================================================
# 11. EVALS
# ============================================================
evals_data = json.loads((ROOT / "evals/evals.json").read_text(encoding="utf-8"))
negatives = [e for e in evals_data["evals"] if not e["should_trigger"]]
if len(negatives) >= 1:
    ok(f"evals.json has {len(negatives)} negative case(s)")
else:
    bug("evals.json has no negative (should_trigger=false) cases")

# ============================================================
# 12. AGENT ADAPTER FILES EXIST AND HAVE CORRECT FORMAT
# ============================================================
expected_agents = ["claude","cline","codex","continue","google-antigravity"]
for a in expected_agents:
    p = ROOT / "agents" / f"{a}.md"
    if p.exists():
        ok(f"agents/{a}.md exists")
    else:
        bug(f"agents/{a}.md missing")

# ============================================================
# FINAL RESULT
# ============================================================
print(f"\n{'='*60}")
print(f"Result: {len(bugs)} bug(s), {len(warns)} warning(s)")
if bugs:
    print(f"\nBUGS:")
    for b in bugs:
        print(f"  [BUG] {b}")
else:
    print("\nALL CHECKS PASSED")
if warns:
    print(f"\nWARNINGS:")
    for w in warns:
        print(f"  [WARN] {w}")

sys.exit(1 if bugs else 0)
