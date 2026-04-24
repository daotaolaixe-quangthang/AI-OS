#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from html import escape
from pathlib import Path


def write_json(output_path: str | Path, payload: dict) -> None:
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


def write_text(output_path: str | Path, content: str) -> None:
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(content, encoding="utf-8")


def _dedupe_keep_order(values: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        if not value or value in seen:
            continue
        seen.add(value)
        result.append(value)
    return result


def build_timeline(selected_frames: list[dict], transcript: dict) -> dict:
    segments = transcript.get("segments") or []
    if not segments:
        return {"schema_version": "1.0.0", "segments": []}

    timeline_segments: list[dict] = []
    for seg_index, segment in enumerate(segments, start=1):
        start_sec = float(segment.get("start_sec", 0.0))
        end_sec = float(segment.get("end_sec", start_sec))
        segment_duration = max(end_sec - start_sec, 0.0)
        midpoint = (start_sec + end_sec) / 2.0
        max_link_distance = max(segment_duration / 2.0, 2.0)

        overlapping = [
            frame for frame in selected_frames
            if start_sec <= float(frame.get("timestamp_sec", 0.0)) <= end_sec
        ]
        linked_frames = list(overlapping)
        if not linked_frames and selected_frames:
            nearest = min(
                selected_frames,
                key=lambda frame: abs(float(frame.get("timestamp_sec", 0.0)) - midpoint),
                default=None,
            )
            if nearest is not None:
                nearest_distance = abs(float(nearest.get("timestamp_sec", 0.0)) - midpoint)
                if nearest_distance <= max_link_distance:
                    linked_frames = [nearest]

        reasons: list[str] = []
        frame_refs: list[str] = []
        for frame in linked_frames:
            reasons.extend(frame.get("selection_reason", []))
            frame_refs.append(frame.get("relative_path", ""))

        timeline_segments.append(
            {
                "id": segment.get("id") or f"seg_{seg_index:04d}",
                "start_sec": round(start_sec, 3),
                "end_sec": round(end_sec, 3),
                "transcript_text": segment.get("text", ""),
                "frame_refs": _dedupe_keep_order(frame_refs),
                "selection_reason": _dedupe_keep_order(reasons),
                "confidence": round(float(segment.get("confidence", 0.0)), 3),
            }
        )

    return {
        "schema_version": "1.0.0",
        "segments": timeline_segments,
    }


def build_summary_markdown(
    video_name: str,
    source_meta: dict,
    processing_meta: dict,
    transcript: dict,
    timeline: dict,
    selected_frames: list[dict],
) -> str:
    warnings = processing_meta.get("warnings", [])
    transcript_segments = transcript.get("segments", [])
    timeline_segments = timeline.get("segments", [])

    transcript_summary = (
        f"Transcript language: {transcript.get('language', 'unknown')} | "
        f"segments: {len(transcript_segments)} | "
        f"backend: {processing_meta.get('transcript_backend', 'unknown')}"
    )
    if not transcript_segments:
        transcript_summary += " | no speech content captured"

    checkpoint_lines: list[str] = []
    # Limit to first 10 segments to keep summary.md compact for agent token budgets.
    for segment in timeline_segments[:10]:
        checkpoint_lines.append(
            f"- {segment['start_sec']:.3f}s–{segment['end_sec']:.3f}s: {segment['transcript_text']}"
        )
    if not checkpoint_lines:
        checkpoint_lines.append("- No timeline transcript segments available.")

    frame_lines: list[str] = []
    for frame in selected_frames:
        frame_lines.append(
            f"- {frame['relative_path']} @ {frame['timestamp_sec']:.3f}s "
            f"({', '.join(frame.get('selection_reason', []))})"
        )
    if not frame_lines:
        frame_lines.append("- No representative frames selected.")

    warning_lines = [f"- {warning}" for warning in warnings] if warnings else ["- None"]

    return "\n".join(
        [
            f"# Video Package Summary — {video_name}",
            "",
            "## Video Metadata",
            f"- Source file: {source_meta.get('file_name', video_name)}",
            f"- Duration: {source_meta.get('duration_seconds', 0.0):.3f}s",
            f"- Size bytes: {source_meta.get('size_bytes', 0)}",
            f"- Has audio: {source_meta.get('has_audio', False)}",
            "",
            "## Packaging Mode",
            f"- Mode: {processing_meta.get('mode', 'balanced')}",
            f"- Frame cap: {processing_meta.get('frame_cap', 0)}",
            f"- Frames selected: {processing_meta.get('frames_selected', 0)}",
            "",
            "## Transcript Summary",
            f"- {transcript_summary}",
            "",
            "## Timeline Checkpoints",
            *checkpoint_lines,
            "",
            "## Selected Frames",
            *frame_lines,
            "",
            "## Warnings and Gaps",
            *warning_lines,
            "",
        ]
    )


def build_package_manifest(source_meta: dict, processing_meta: dict, outputs: dict) -> dict:
    return {
        "schema_version": "1.0.0",
        "source": source_meta,
        "processing": processing_meta,
        "outputs": outputs,
    }


def build_report(
    source_meta: dict,
    processing_meta: dict,
    filter_stats: dict,
    selected_frames: list[dict],
    transcript: dict,
    warnings: list[str],
) -> dict:
    return {
        "video": source_meta.get("file_name"),
        "duration_seconds": source_meta.get("duration_seconds"),
        "mode": processing_meta.get("mode"),
        "frame_cap": processing_meta.get("frame_cap"),
        "frames_selected": len(selected_frames),
        "candidate_frames": filter_stats.get("candidate_frames", 0),
        "removed_blurry": filter_stats.get("removed_blurry", 0),
        "removed_duplicate": filter_stats.get("removed_duplicate", 0),
        "transcript_backend": processing_meta.get("transcript_backend"),
        "transcript_segments": len(transcript.get("segments", [])),
        "warnings": warnings,
        "thresholds": filter_stats.get("thresholds", {}),
        "selected_frames": [
            {
                "relative_path": frame.get("relative_path"),
                "timestamp_sec": frame.get("timestamp_sec"),
                "score": frame.get("total_score"),
                "selection_reason": frame.get("selection_reason", []),
            }
            for frame in selected_frames
        ],
    }


def build_preview_html(video_name: str, selected_frames: list[dict]) -> str:
    cards = []
    for frame in selected_frames:
        cards.append(
            "\n".join(
                [
                    '<div class="card">',
                    f'  <img src="../{escape(frame.get("relative_path", ""))}" alt="{escape(frame.get("relative_path", ""))}">',
                    f'  <div class="meta">{frame.get("timestamp_sec", 0.0):.3f}s — {escape(", ".join(frame.get("selection_reason", [])))}</div>',
                    '</div>',
                ]
            )
        )

    return f"""<!DOCTYPE html>
<html lang=\"en\">
<head>
  <meta charset=\"UTF-8\">
  <meta name=\"viewport\" content=\"width=device-width, initial-scale=1.0\">
  <title>Video Package Preview — {escape(video_name)}</title>
  <style>
    body {{ font-family: Arial, sans-serif; background: #111827; color: #e5e7eb; margin: 0; padding: 24px; }}
    h1 {{ margin-top: 0; }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 16px; }}
    .card {{ background: #1f2937; border-radius: 10px; overflow: hidden; border: 1px solid #374151; }}
    img {{ width: 100%; display: block; aspect-ratio: 16/9; object-fit: cover; }}
    .meta {{ padding: 10px 12px; font-size: 12px; color: #d1d5db; }}
  </style>
</head>
<body>
  <h1>Video Package Preview — {escape(video_name)}</h1>
  <div class=\"grid\">{''.join(cards)}</div>
</body>
</html>"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Build timeline.json and summary.md from selected frames and transcript JSON.")
    parser.add_argument("--video-name", required=True, help="Display name for the summary")
    parser.add_argument("--source-json", required=True, help="Path to source metadata JSON")
    parser.add_argument("--processing-json", required=True, help="Path to processing metadata JSON")
    parser.add_argument("--frames-json", required=True, help="Path to selected frames JSON")
    parser.add_argument("--transcript-json", required=True, help="Path to transcript.json")
    parser.add_argument("--timeline-out", required=True, help="Destination timeline.json path")
    parser.add_argument("--summary-out", required=True, help="Destination summary.md path")
    args = parser.parse_args()

    source_meta = json.loads(Path(args.source_json).read_text(encoding="utf-8"))
    processing_meta = json.loads(Path(args.processing_json).read_text(encoding="utf-8"))
    selected_frames = json.loads(Path(args.frames_json).read_text(encoding="utf-8"))
    transcript = json.loads(Path(args.transcript_json).read_text(encoding="utf-8"))

    timeline = build_timeline(selected_frames, transcript)
    summary = build_summary_markdown(
        video_name=args.video_name,
        source_meta=source_meta,
        processing_meta=processing_meta,
        transcript=transcript,
        timeline=timeline,
        selected_frames=selected_frames,
    )
    write_json(args.timeline_out, timeline)
    write_text(args.summary_out, summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
