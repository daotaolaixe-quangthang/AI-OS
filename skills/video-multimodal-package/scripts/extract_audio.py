#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from pathlib import Path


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


def probe_audio_stream(video_path: str | Path) -> bool:
    ffprobe = _require_binary("ffprobe")
    cmd = [
        ffprobe,
        "-v",
        "error",
        "-select_streams",
        "a:0",
        "-show_entries",
        "stream=codec_type",
        "-of",
        "json",
        str(video_path),
    ]
    result = _run(cmd)
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "ffprobe could not inspect audio streams")

    data = json.loads(result.stdout or "{}")
    return bool(data.get("streams"))


def extract_audio(
    video_path: str | Path,
    output_path: str | Path,
    sample_rate: int = 16000,
    channels: int = 1,
) -> dict:
    video_path = Path(video_path)
    output_path = Path(output_path)

    if not video_path.exists():
        raise FileNotFoundError(f"Video not found: {video_path}")

    has_audio = probe_audio_stream(video_path)
    if not has_audio:
        return {
            "has_audio": False,
            "created": False,
            "output_path": None,
            "sample_rate": sample_rate,
            "channels": channels,
            "warning": "no_audio_track",
        }

    ffmpeg = _require_binary("ffmpeg")
    output_path.parent.mkdir(parents=True, exist_ok=True)

    cmd = [
        ffmpeg,
        "-y",
        "-i",
        str(video_path),
        "-vn",
        "-ac",
        str(channels),
        "-ar",
        str(sample_rate),
        "-c:a",
        "pcm_s16le",
        str(output_path),
    ]
    result = _run(cmd)
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "ffmpeg audio extraction failed")

    return {
        "has_audio": True,
        "created": True,
        "output_path": str(output_path),
        "sample_rate": sample_rate,
        "channels": channels,
        "warning": None,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Extract mono 16k WAV audio from a video file.")
    parser.add_argument("--input", required=True, help="Path to local video file")
    parser.add_argument("--output", required=True, help="Destination WAV path")
    parser.add_argument("--sample-rate", type=int, default=16000, help="Output sample rate")
    parser.add_argument("--channels", type=int, default=1, help="Output channel count")
    parser.add_argument("--json", action="store_true", help="Print JSON result")
    args = parser.parse_args()

    try:
        result = extract_audio(
            video_path=args.input,
            output_path=args.output,
            sample_rate=args.sample_rate,
            channels=args.channels,
        )
    except Exception as exc:
        if args.json:
            print(json.dumps({"error": str(exc)}, indent=2, ensure_ascii=False))
        else:
            print(f"[ERROR] {exc}")
        return 1

    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    elif result["has_audio"]:
        print(f"[OK] Audio extracted: {result['output_path']}")
    else:
        print("[WARN] No audio track detected.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
