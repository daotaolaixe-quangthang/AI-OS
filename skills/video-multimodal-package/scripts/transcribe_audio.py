#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import math
import os
import shutil
import subprocess
import tempfile
from pathlib import Path


def empty_transcript(language: str = "unknown") -> dict:
    return {
        "schema_version": "1.0.0",
        "language": language,
        "segments": [],
    }


def default_model_size(mode: str) -> str:
    return {
        "fast": "base",
        "balanced": "small",
        "detail": "medium",
    }.get(mode, "small")


def _confidence_from_logprob(avg_logprob: float | None) -> float:
    if avg_logprob is None:
        return 0.0
    return round(max(0.0, min(1.0, math.exp(avg_logprob))), 3)


def _format_srt_timestamp(seconds: float) -> str:
    millis = int(round(max(0.0, seconds) * 1000))
    hours, rem = divmod(millis, 3_600_000)
    minutes, rem = divmod(rem, 60_000)
    secs, millis = divmod(rem, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def write_transcript_json(output_path: str | Path, transcript: dict) -> None:
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(transcript, indent=2, ensure_ascii=False), encoding="utf-8")


def write_transcript_srt(output_path: str | Path, transcript: dict) -> None:
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    lines: list[str] = []
    for idx, segment in enumerate(transcript.get("segments", []), start=1):
        lines.append(str(idx))
        lines.append(
            f"{_format_srt_timestamp(float(segment['start_sec']))} --> "
            f"{_format_srt_timestamp(float(segment['end_sec']))}"
        )
        lines.append((segment.get("text") or "").strip())
        lines.append("")

    output_path.write_text("\n".join(lines), encoding="utf-8")


def _transcribe_faster_whisper(
    audio_path: str | Path,
    language: str = "auto",
    model_size: str = "small",
) -> dict:
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise RuntimeError(
            "faster-whisper is not installed. Install it or choose another backend."
        ) from exc

    model = WhisperModel(model_size, device="cpu", compute_type="int8")
    segments, info = model.transcribe(
        str(audio_path),
        language=None if language in {"", "auto"} else language,
        vad_filter=True,
    )

    normalized = []
    for index, segment in enumerate(segments, start=1):
        text = (segment.text or "").strip()
        if not text:
            continue
        normalized.append(
            {
                "id": f"seg_{index:04d}",
                "start_sec": round(float(segment.start), 3),
                "end_sec": round(float(segment.end), 3),
                "text": text,
                "confidence": _confidence_from_logprob(getattr(segment, "avg_logprob", None)),
            }
        )

    detected_language = getattr(info, "language", None) or (language if language != "auto" else "unknown")
    return {
        "schema_version": "1.0.0",
        "language": detected_language,
        "segments": normalized,
    }


def _timestamp_to_seconds(value: str) -> float:
    value = value.replace(",", ".")
    parts = value.split(":")
    if len(parts) != 3:
        return 0.0
    hours, minutes, seconds = parts
    return int(hours) * 3600 + int(minutes) * 60 + float(seconds)


def _transcribe_whisper_cpp(
    audio_path: str | Path,
    language: str = "auto",
    model_size: str | None = None,
) -> dict:
    binary = os.environ.get("WHISPER_CPP_BIN") or shutil.which("whisper-cli")
    model_path = os.environ.get("WHISPER_CPP_MODEL")
    if not binary:
        raise RuntimeError("whisper.cpp backend requested but WHISPER_CPP_BIN/whisper-cli is unavailable")
    if not model_path:
        raise RuntimeError("whisper.cpp backend requested but WHISPER_CPP_MODEL is not set")

    with tempfile.TemporaryDirectory(prefix="video_pkg_whispercpp_") as temp_dir:
        prefix = Path(temp_dir) / "transcript"
        cmd = [binary, "-m", model_path, "-f", str(audio_path), "-oj", "-of", str(prefix)]
        if language not in {"", "auto"}:
            cmd.extend(["-l", language])

        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if result.returncode != 0:
            raise RuntimeError(result.stderr.strip() or "whisper.cpp transcription failed")

        json_path = prefix.with_suffix(".json")
        if not json_path.exists():
            raise RuntimeError("whisper.cpp did not produce JSON output")

        data = json.loads(json_path.read_text(encoding="utf-8"))
        items = data.get("transcription") or data.get("segments") or []
        result_meta = data.get("result") or {}
        detected_language = (
            result_meta.get("language")
            or data.get("language")
            or (language if language != "auto" else "unknown")
        )

        normalized = []
        for index, item in enumerate(items, start=1):
            text = (item.get("text") or "").strip()
            if not text:
                continue

            start_sec = 0.0
            end_sec = 0.0
            offsets = item.get("offsets") or {}
            timestamps = item.get("timestamps") or {}
            if offsets:
                start_sec = float(offsets.get("from", offsets.get("start", 0))) / 1000.0
                end_sec = float(offsets.get("to", offsets.get("end", 0))) / 1000.0
            elif timestamps:
                start_sec = _timestamp_to_seconds(str(timestamps.get("from", "00:00:00,000")))
                end_sec = _timestamp_to_seconds(str(timestamps.get("to", "00:00:00,000")))
            else:
                start_sec = float(item.get("start_sec", item.get("start", 0.0)))
                end_sec = float(item.get("end_sec", item.get("end", 0.0)))

            normalized.append(
                {
                    "id": f"seg_{index:04d}",
                    "start_sec": round(start_sec, 3),
                    "end_sec": round(end_sec, 3),
                    "text": text,
                    "confidence": round(float(item.get("confidence", 0.0)), 3),
                }
            )

    return {
        "schema_version": "1.0.0",
        "language": detected_language,
        "segments": normalized,
    }


def transcribe_audio(
    audio_path: str | Path,
    backend: str = "faster-whisper",
    language: str = "auto",
    model_size: str | None = None,
    mode: str = "balanced",
) -> dict:
    model_size = model_size or default_model_size(mode)
    if backend == "faster-whisper":
        return _transcribe_faster_whisper(audio_path, language=language, model_size=model_size)
    if backend == "whisper.cpp":
        return _transcribe_whisper_cpp(audio_path, language=language, model_size=model_size)
    raise RuntimeError(f"Unsupported transcript backend: {backend}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Transcribe an extracted audio file into normalized transcript outputs.")
    parser.add_argument("--input", required=True, help="Path to WAV audio file")
    parser.add_argument("--backend", default="faster-whisper", choices=["faster-whisper", "whisper.cpp"], help="Transcript backend")
    parser.add_argument("--language", default="auto", help="Language hint or auto")
    parser.add_argument("--mode", default="balanced", choices=["fast", "balanced", "detail"], help="Packaging mode for default model sizing")
    parser.add_argument("--model-size", default=None, help="Override transcript model size")
    parser.add_argument("--output-json", default=None, help="Destination transcript.json path")
    parser.add_argument("--output-srt", default=None, help="Destination transcript.srt path")
    args = parser.parse_args()

    try:
        transcript = transcribe_audio(
            audio_path=args.input,
            backend=args.backend,
            language=args.language,
            model_size=args.model_size,
            mode=args.mode,
        )
    except Exception as exc:
        print(f"[ERROR] {exc}")
        return 1

    if args.output_json:
        write_transcript_json(args.output_json, transcript)
    if args.output_srt:
        write_transcript_srt(args.output_srt, transcript)

    if not args.output_json and not args.output_srt:
        print(json.dumps(transcript, indent=2, ensure_ascii=False))
    else:
        print(f"[OK] Transcript segments: {len(transcript.get('segments', []))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
