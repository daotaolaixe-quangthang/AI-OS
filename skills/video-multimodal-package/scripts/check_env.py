#!/usr/bin/env python3
"""
check_env.py -- Self-check script for video-multimodal-package dependencies.

Usage:
    python scripts/check_env.py

Exit codes:
    0  All critical dependencies present.
    1  One or more critical dependencies are missing.
"""

from __future__ import annotations

import subprocess
import sys
from importlib import import_module
from typing import NamedTuple


class Check(NamedTuple):
    name: str
    critical: bool
    install_cmd: str | None


# ---------------------------------------------------------------------------
# Check definitions
# ---------------------------------------------------------------------------

PYTHON_MIN = (3, 10)

IMPORT_CHECKS: list[tuple[Check, str]] = [
    # (Check, python_module_to_import)
    (Check("opencv-python (cv2)", critical=True, install_cmd="pip install opencv-python"), "cv2"),
    (Check("numpy", critical=True, install_cmd="pip install numpy"), "numpy"),
    (Check("Pillow (PIL)", critical=True, install_cmd="pip install Pillow"), "PIL"),
    (Check("ImageHash", critical=True, install_cmd="pip install imagehash"), "imagehash"),
    (Check("faster-whisper", critical=False, install_cmd="pip install faster-whisper"), "faster_whisper"),
]

# Columns
W_NAME = 32
W_STATUS = 8


def _row(name: str, status: str, note: str = "") -> str:
    status_str = f"[{status}]"
    return f"  {name:<{W_NAME}} {status_str:<{W_STATUS}}  {note}".rstrip()


# ---------------------------------------------------------------------------
# Individual checks
# ---------------------------------------------------------------------------

def check_python() -> tuple[bool, str]:
    v = sys.version_info[:2]
    ok = v >= PYTHON_MIN
    note = f"Python {v[0]}.{v[1]} (need {PYTHON_MIN[0]}.{PYTHON_MIN[1]}+)"
    return ok, note


def check_ffmpeg() -> tuple[bool, str]:
    try:
        result = subprocess.run(
            ["ffmpeg", "-version"],
            capture_output=True, text=True, timeout=5,
        )
        if result.returncode == 0:
            first_line = result.stdout.splitlines()[0] if result.stdout else ""
            return True, first_line[:60]
        return False, "ffmpeg returned non-zero exit code"
    except FileNotFoundError:
        return False, "ffmpeg not found on PATH — install from https://ffmpeg.org/download.html"
    except Exception as exc:  # noqa: BLE001
        return False, f"error: {exc}"


def check_ffprobe() -> tuple[bool, str]:
    try:
        result = subprocess.run(
            ["ffprobe", "-version"],
            capture_output=True, text=True, timeout=5,
        )
        return result.returncode == 0, ("OK" if result.returncode == 0 else "non-zero exit")
    except FileNotFoundError:
        return False, "ffprobe not found — usually ships with ffmpeg"
    except Exception as exc:  # noqa: BLE001
        return False, f"error: {exc}"


def check_import(module_name: str) -> tuple[bool, str]:
    try:
        import_module(module_name)
        return True, ""
    except ImportError as exc:
        return False, str(exc)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> int:
    print()
    print("video-multimodal-package — environment check")
    print("=" * 56)
    print()

    failures: list[str] = []
    warnings: list[str] = []

    # --- Python version ---
    print("  Runtime")
    ok, note = check_python()
    status = "PASS" if ok else "FAIL"
    print(_row("Python version", status, note))
    if not ok:
        failures.append(f"Python {PYTHON_MIN[0]}.{PYTHON_MIN[1]}+ required")

    print()

    # --- FFmpeg tools ---
    print("  FFmpeg")
    for label, checker in [("ffmpeg", check_ffmpeg), ("ffprobe", check_ffprobe)]:
        ok, note = checker()
        status = "PASS" if ok else "FAIL"
        print(_row(label, status, note))
        if not ok:
            failures.append(f"{label} not available — install from https://ffmpeg.org/download.html")

    print()

    # --- Python imports ---
    print("  Python packages")
    for check, module in IMPORT_CHECKS:
        ok, note = check_import(module)
        if ok:
            status = "PASS"
            note = ""
        else:
            status = "FAIL" if check.critical else "WARN"

        print(_row(check.name, status, note))

        if not ok:
            fix = f"  → {check.install_cmd}" if check.install_cmd else ""
            if check.critical:
                failures.append(f"Missing: {check.name}{fix}")
            else:
                warnings.append(
                    f"Optional backend missing: {check.name}{fix}\n"
                    "    Without this, transcription will be skipped and\n"
                    "    package.json will report transcript_backend_unavailable."
                )

    print()

    # --- Summary ---
    if failures:
        print("  RESULT: FAIL — critical dependencies missing")
        print()
        for f in failures:
            print(f"  ✗ {f}")
        print()
    elif warnings:
        print("  RESULT: WARN — all critical deps present; optional backend missing")
        print()
        for w in warnings:
            for line in w.splitlines():
                print(f"  ! {line}")
        print()
    else:
        print("  RESULT: PASS — all dependencies ready")
        print()

    # --- Windows HuggingFace symlink note ---
    if not failures and sys.platform == "win32":
        faster_whisper_ok = any(
            module == "faster_whisper" and check_import(module)[0]
            for _, module in IMPORT_CHECKS
        )
        if faster_whisper_ok:
            print(
                "  Note (Windows): huggingface-hub may print a symlink warning on first model\n"
                "  download. This is non-fatal — the model cache still works in copy mode.\n"
                "  To silence it permanently, enable Developer Mode in Windows Settings.\n"
            )

    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
