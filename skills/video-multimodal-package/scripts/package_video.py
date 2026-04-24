#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from pathlib import Path
from typing import Any


WARNING_NO_AUDIO = "no_audio_track"
WARNING_NO_SPEECH = "no_speech_detected"
WARNING_SPARSE_FRAMES = "sparse_frame_selection"
WARNING_TRANSCRIPT_BACKEND_UNAVAILABLE = "transcript_backend_unavailable"


def _require_binary(name: str) -> str:
    path = shutil.which(name)
    if not path:
        raise RuntimeError(f"Required binary not found on PATH: {name}")
    return path


def _run(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


def _script_dir() -> Path:
    return Path(__file__).resolve().parent


def _mode_settings(mode: str) -> dict[str, Any]:
    settings = {
        "fast": {
            "frame_cap": 8,
            "fps": 0.5,
            "blur_threshold": 80.0,
            "similarity_threshold": 0.70,
            "jpeg_quality": 3,
            "phash_size": 16,
            "scene_threshold": 27.0,
        },
        "balanced": {
            "frame_cap": 16,
            "fps": 1.0,
            "blur_threshold": 80.0,
            "similarity_threshold": 0.70,
            "jpeg_quality": 2,
            "phash_size": 16,
            "scene_threshold": 27.0,
        },
        "detail": {
            "frame_cap": 32,
            "fps": 2.0,
            "blur_threshold": 70.0,
            "similarity_threshold": 0.75,
            "jpeg_quality": 2,
            "phash_size": 16,
            "scene_threshold": 24.0,
        },
    }
    if mode not in settings:
        raise RuntimeError(f"Unsupported mode: {mode}")
    return settings[mode]


def probe_video(video_path: str | Path) -> dict:
    ffprobe = _require_binary("ffprobe")
    cmd = [
        ffprobe,
        "-v",
        "error",
        "-show_entries",
        "format=duration,size:stream=index,codec_type,width,height",
        "-of",
        "json",
        str(video_path),
    ]
    result = _run(cmd)
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "ffprobe failed to inspect source video")

    data = json.loads(result.stdout or "{}")
    fmt = data.get("format", {})
    streams = data.get("streams", [])

    video_stream = next((stream for stream in streams if stream.get("codec_type") == "video"), {})
    has_audio = any(stream.get("codec_type") == "audio" for stream in streams)

    return {
        "video_path": str(Path(video_path).resolve()),
        "file_name": Path(video_path).name,
        "duration_seconds": round(float(fmt.get("duration", 0.0) or 0.0), 3),
        "size_bytes": int(float(fmt.get("size", 0) or 0)),
        "has_audio": has_audio,
        "width": video_stream.get("width"),
        "height": video_stream.get("height"),
    }


def _extract_candidates(
    video_path: Path,
    raw_dir: Path,
    mode_settings: dict[str, Any],
    duration_seconds: float,
) -> list[dict]:
    ffmpeg = _require_binary("ffmpeg")
    raw_dir.mkdir(parents=True, exist_ok=True)
    output_pattern = str(raw_dir / "candidate_%06d.jpg")

    fps = mode_settings["fps"]
    cmd = [
        ffmpeg,
        "-y",
        "-i",
        str(video_path),
        "-vf",
        f"fps={fps}",
        "-q:v",
        str(mode_settings["jpeg_quality"]),
        output_pattern,
    ]
    result = _run(cmd)
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "ffmpeg frame extraction failed")

    frames = sorted(raw_dir.glob("candidate_*.jpg"))
    if not frames:
        return []

    duration = max(float(duration_seconds or 0.0), 0.0)
    total = len(frames)
    candidates = []
    for index, frame_path in enumerate(frames):
        timestamp_sec = 0.0
        if total > 1 and duration > 0:
            timestamp_sec = (index / max(total - 1, 1)) * duration
        candidates.append(
            {
                "path": str(frame_path),
                "timestamp_sec": round(timestamp_sec, 3),
                "selection_reason": ["candidate_sampling"],
            }
        )
    return candidates


def _blur_score(image_path: str) -> float:
    import cv2

    img = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
    if img is None:
        return 0.0
    return float(cv2.Laplacian(img, cv2.CV_64F).var())


def _phash(image_path: str, hash_size: int):
    from PIL import Image
    import imagehash

    with Image.open(image_path) as img:
        return imagehash.phash(img, hash_size=hash_size)


def _score_frame(image_path: str) -> dict[str, float]:
    import cv2
    import numpy as np

    bgr = cv2.imread(image_path)
    if bgr is None:
        return {
            "sharpness": 0.0,
            "colorfulness": 0.0,
            "brightness": 0.0,
            "contrast": 0.0,
            "composition": 0.0,
            "total": 0.0,
        }

    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)

    sharpness = min(float(cv2.Laplacian(gray, cv2.CV_64F).var()) / 600.0, 1.0)
    brightness = 1.0 - abs(float(np.mean(gray)) - 128.0) / 128.0
    contrast = min(float(np.std(gray)) / 80.0, 1.0)

    b = bgr[:, :, 0].astype(float)
    g = bgr[:, :, 1].astype(float)
    r = bgr[:, :, 2].astype(float)
    rg = abs(r - g)
    yb = abs(0.5 * (r + g) - b)
    colorfulness = min(float(rg.mean() + yb.mean()) / 80.0, 1.0)

    edges = cv2.Canny(gray, 80, 180)
    total_edges = float(edges.sum())
    if total_edges == 0:
        composition = 0.0
    else:
        h, w = edges.shape
        center = edges[h // 4: 3 * h // 4, w // 4: 3 * w // 4]
        composition = min(float(center.sum()) / (total_edges + 1e-6) * 1.5, 1.0)

    total = (
        sharpness * 0.35
        + colorfulness * 0.20
        + brightness * 0.20
        + contrast * 0.15
        + composition * 0.10
    )

    return {
        "sharpness": round(sharpness, 3),
        "colorfulness": round(colorfulness, 3),
        "brightness": round(brightness, 3),
        "contrast": round(contrast, 3),
        "composition": round(composition, 3),
        "total": round(total, 3),
    }


def _filter_and_score_candidates(candidates: list[dict], mode_settings: dict[str, Any]) -> tuple[list[dict], dict]:
    blur_threshold = mode_settings["blur_threshold"]
    similarity_threshold = mode_settings["similarity_threshold"]
    phash_size = mode_settings["phash_size"]
    max_bits = phash_size * phash_size

    filtered: list[dict] = []
    kept_hashes = []
    removed_blurry = 0
    removed_duplicate = 0

    for candidate in candidates:
        blur = _blur_score(candidate["path"])
        if blur < blur_threshold:
            removed_blurry += 1
            continue

        current_hash = _phash(candidate["path"], phash_size)
        is_duplicate = False
        for previous_hash in kept_hashes:
            similarity = 1.0 - ((current_hash - previous_hash) / max_bits)
            if similarity >= similarity_threshold:
                is_duplicate = True
                break
        if is_duplicate:
            removed_duplicate += 1
            continue

        kept_hashes.append(current_hash)
        frame_scores = _score_frame(candidate["path"])
        scored = dict(candidate)
        scored["blur_score"] = round(blur, 3)
        scored.update({f"score_{k}": v for k, v in frame_scores.items() if k != "total"})
        scored["total_score"] = frame_scores["total"]
        filtered.append(scored)

    stats = {
        "candidate_frames": len(candidates),
        "removed_blurry": removed_blurry,
        "removed_duplicate": removed_duplicate,
        "thresholds": {
            "blur_threshold": blur_threshold,
            "similarity_threshold": similarity_threshold,
            "fps": mode_settings["fps"],
        },
    }
    return filtered, stats


def _select_representative_frames(scored_frames: list[dict], duration_seconds: float, frame_cap: int) -> list[dict]:
    if not scored_frames:
        return []

    if len(scored_frames) <= frame_cap:
        chosen = sorted(scored_frames, key=lambda item: item["timestamp_sec"])
    else:
        buckets = max(1, frame_cap)
        bucket_size = max(duration_seconds / buckets, 0.001)
        chosen: list[dict] = []
        used_paths: set[str] = set()

        for bucket_index in range(buckets):
            bucket_start = bucket_index * bucket_size
            bucket_end = duration_seconds + 1e-6 if bucket_index == buckets - 1 else (bucket_index + 1) * bucket_size
            bucket_frames = [
                frame for frame in scored_frames
                if bucket_start <= frame["timestamp_sec"] < bucket_end and frame["path"] not in used_paths
            ]
            if bucket_frames:
                best = max(bucket_frames, key=lambda item: item["total_score"])
                best = dict(best)
                best["selection_reason"] = _append_reason(best.get("selection_reason", []), "bucket_best")
                chosen.append(best)
                used_paths.add(best["path"])

        if len(chosen) < frame_cap:
            remaining = sorted(
                [frame for frame in scored_frames if frame["path"] not in used_paths],
                key=lambda item: item["total_score"],
                reverse=True,
            )
            for frame in remaining:
                if len(chosen) >= frame_cap:
                    break
                frame = dict(frame)
                frame["selection_reason"] = _append_reason(frame.get("selection_reason", []), "high_score")
                chosen.append(frame)
                used_paths.add(frame["path"])

        chosen = sorted(chosen, key=lambda item: item["timestamp_sec"])

    final_selected: list[dict] = []
    for rank, frame in enumerate(chosen[:frame_cap], start=1):
        frame = dict(frame)
        frame["rank"] = rank
        final_selected.append(frame)
    return final_selected


def _append_reason(reasons: list[str], reason: str) -> list[str]:
    existing = list(reasons)
    if reason not in existing:
        existing.append(reason)
    return existing


def _copy_selected_frames(selected_frames: list[dict], frames_dir: Path) -> list[dict]:
    frames_dir.mkdir(parents=True, exist_ok=True)
    copied: list[dict] = []
    for frame in selected_frames:
        timestamp_ms = int(round(float(frame["timestamp_sec"]) * 1000))
        filename = f"frame_{frame['rank']:04d}_t{timestamp_ms:010d}ms.jpg"
        destination = frames_dir / filename
        shutil.copy2(frame["path"], destination)
        updated = dict(frame)
        updated["relative_path"] = f"frames/{filename}"
        updated["output_path"] = str(destination)
        copied.append(updated)
    return copied


def _write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


def _reset_output_dir(path: Path, overwrite: bool = True) -> None:
    import sys
    if path.exists():
        if not overwrite:
            raise FileExistsError(
                f"Output package already exists: {path}\n"
                "Remove it manually or omit --no-overwrite to replace it."
            )
        print(f"[WARN] Output directory already exists and will be replaced: {path}", file=sys.stderr)
        shutil.rmtree(path)
    path.mkdir(parents=True, exist_ok=True)


def package_video(
    input_path: str | Path,
    output_root: str | Path,
    mode: str = "balanced",
    language: str = "auto",
    transcript_backend: str = "faster-whisper",
    keep_intermediates: bool = False,
    generate_preview: bool = True,
    overwrite: bool = True,
) -> dict:
    try:
        from .extract_audio import extract_audio
        from .transcribe_audio import empty_transcript, transcribe_audio, write_transcript_json, write_transcript_srt
        from .merge_timeline import (
            build_package_manifest,
            build_preview_html,
            build_report,
            build_summary_markdown,
            build_timeline,
            write_json,
            write_text,
        )
    except ImportError:
        from extract_audio import extract_audio
        from transcribe_audio import empty_transcript, transcribe_audio, write_transcript_json, write_transcript_srt
        from merge_timeline import (
            build_package_manifest,
            build_preview_html,
            build_report,
            build_summary_markdown,
            build_timeline,
            write_json,
            write_text,
        )

    input_path = Path(input_path)
    if not input_path.exists():
        raise FileNotFoundError(f"Input video not found: {input_path}")

    output_root = Path(output_root)
    package_dir = output_root / input_path.stem
    frames_dir = package_dir / "frames"
    artifacts_dir = package_dir / "artifacts"
    temp_dir = package_dir / "_tmp"
    raw_frames_dir = temp_dir / "raw_frames"
    audio_dir = temp_dir / "audio"

    _reset_output_dir(package_dir, overwrite=overwrite)
    frames_dir.mkdir(parents=True, exist_ok=True)
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    temp_dir.mkdir(parents=True, exist_ok=True)

    try:
        settings = _mode_settings(mode)
        source_meta = probe_video(input_path)

        candidates = _extract_candidates(
            input_path,
            raw_frames_dir,
            settings,
            source_meta["duration_seconds"],
        )
        scored_frames, filter_stats = _filter_and_score_candidates(candidates, settings)
        selected = _select_representative_frames(scored_frames, source_meta["duration_seconds"], settings["frame_cap"])
        selected = _copy_selected_frames(selected, frames_dir)

        warnings: list[str] = []
        if not source_meta.get("has_audio"):
            warnings.append(WARNING_NO_AUDIO)
        if not selected:
            warnings.append(WARNING_SPARSE_FRAMES)

        audio_output = audio_dir / "audio.wav"
        audio_result = extract_audio(input_path, audio_output)
        if audio_result.get("warning") and audio_result["warning"] not in warnings:
            warnings.append(audio_result["warning"])

        transcription_succeeded = False
        transcript_language = "unknown" if language == "auto" else language
        if audio_result["has_audio"] and audio_result["created"]:
            try:
                transcript = transcribe_audio(
                    audio_path=audio_result["output_path"],
                    backend=transcript_backend,
                    language=language,
                    mode=mode,
                )
                transcription_succeeded = True
                transcript_language = transcript.get("language", transcript_language)
            except RuntimeError as exc:
                message = str(exc)
                backend_unavailable = (
                    "not installed" in message
                    or "unavailable" in message
                    or "not set" in message
                    or "not found" in message
                    or "WHISPER_CPP_BIN" in message
                    or "WHISPER_CPP_MODEL" in message
                )
                if not backend_unavailable:
                    raise
                transcript = empty_transcript(language=transcript_language)
                warnings.append(WARNING_TRANSCRIPT_BACKEND_UNAVAILABLE)
        else:
            transcript = empty_transcript(language=transcript_language)

        if transcription_succeeded and not transcript.get("segments"):
            warnings.append(WARNING_NO_SPEECH)

        transcript_json_path = package_dir / "transcript.json"
        transcript_srt_path = package_dir / "transcript.srt"
        write_transcript_json(transcript_json_path, transcript)
        write_transcript_srt(transcript_srt_path, transcript)

        processing_meta = {
            "mode": mode,
            "frame_cap": settings["frame_cap"],
            "frames_selected": len(selected),
            "transcript_backend": transcript_backend,
            "language": transcript_language,
            "warnings": sorted(set(warnings)),
        }

        outputs = {
            "summary_md": "summary.md",
            "timeline_json": "timeline.json",
            "transcript_json": "transcript.json",
            "transcript_srt": "transcript.srt",
            "frames_dir": "frames",
            "report_json": "artifacts/report.json",
        }

        package_manifest = build_package_manifest(source_meta, processing_meta, outputs)
        _write_json(package_dir / "package.json", package_manifest)

        timeline = build_timeline(selected, transcript)
        write_json(package_dir / "timeline.json", timeline)

        summary = build_summary_markdown(
            video_name=input_path.name,
            source_meta=source_meta,
            processing_meta=processing_meta,
            transcript=transcript,
            timeline=timeline,
            selected_frames=selected,
        )
        write_text(package_dir / "summary.md", summary)

        report = build_report(source_meta, processing_meta, filter_stats, selected, transcript, sorted(set(warnings)))
        write_json(artifacts_dir / "report.json", report)

        if generate_preview and selected:
            preview = build_preview_html(input_path.name, selected)
            write_text(artifacts_dir / "preview.html", preview)

        return {
            "package_dir": str(package_dir),
            "package_json": str(package_dir / "package.json"),
            "frames_selected": len(selected),
            "warnings": sorted(set(warnings)),
        }
    finally:
        if not keep_intermediates:
            shutil.rmtree(temp_dir, ignore_errors=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="Package a local video into multimodal artifacts for AI agents.")
    parser.add_argument("--input", required=True, help="Path to a local video file")
    parser.add_argument("--output", required=True, help="Root output directory for packaged artifacts")
    parser.add_argument("--mode", default="balanced", choices=["fast", "balanced", "detail"], help="Packaging mode")
    parser.add_argument("--language", default="auto", help="Language hint for transcription")
    parser.add_argument("--backend", default="faster-whisper", choices=["faster-whisper", "whisper.cpp"], help="Transcript backend")
    parser.add_argument("--keep-intermediates", action="store_true", help="Preserve temporary extraction artifacts")
    parser.add_argument("--no-preview", action="store_true", help="Do not generate preview.html")
    parser.add_argument("--no-overwrite", action="store_true", help="Fail instead of replacing an existing output package")
    parser.add_argument("--json", action="store_true", help="Print JSON result")
    args = parser.parse_args()

    try:
        result = package_video(
            input_path=args.input,
            output_root=args.output,
            mode=args.mode,
            language=args.language,
            transcript_backend=args.backend,
            keep_intermediates=args.keep_intermediates,
            generate_preview=not args.no_preview,
            overwrite=not args.no_overwrite,
        )
    except Exception as exc:
        if args.json:
            print(json.dumps({"error": str(exc)}, indent=2, ensure_ascii=False))
        else:
            print(f"[ERROR] {exc}")
        return 1

    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print(f"[OK] Package created: {result['package_dir']}")
        if result["warnings"]:
            print(f"[WARN] {', '.join(result['warnings'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
