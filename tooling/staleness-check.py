#!/usr/bin/env python3
"""
staleness-check.py v1.0 -- AI-OS skill staleness detection
Zero external dependencies -- pure Python stdlib only.

Usage:
  python tooling/staleness-check.py skills/<skill>
  python tooling/staleness-check.py skills/<skill> --check-deps
  python tooling/staleness-check.py skills/
  python tooling/staleness-check.py skills/ --json
  python tooling/staleness-check.py skills/ --check-deps

Exit codes:
  0 -- all fresh (or within review window)
  1 -- one or more skills overdue for review
  2 -- one or more dependency URLs unreachable
"""

import json
import os
import re
import sys
import subprocess
from datetime import date, datetime
from pathlib import Path
from urllib.request import urlopen, Request
from urllib.error import URLError, HTTPError

# ---------------------------------------------------------------------------
REPO_ROOT  = Path(__file__).parent.parent
SKILLS_DIR = REPO_ROOT / "skills"

# Days a skill is considered "almost overdue" (warn before hard deadline)
WARN_AHEAD_DAYS = 14
HTTP_TIMEOUT    = 10  # seconds per URL check

# ---------------------------------------------------------------------------
# Shared YAML parser -- canonical source: tooling/_yaml_shared.py
# Handles 3-level YAML nesting (dependencies.external[].url etc.)
# ---------------------------------------------------------------------------
from _yaml_shared import parse_yaml_minimal as _parse_yaml_minimal

def _load_manifest(skill_dir: Path) -> tuple[dict, str]:
    """Return (parsed_dict, raw_text). Returns ({}, '') on error."""
    p = skill_dir / "manifest.yaml"
    if not p.exists():
        return {}, ""
    raw = p.read_text(encoding="utf-8", errors="replace")
    return _parse_yaml_minimal(raw), raw


def _extract_external_deps_raw(raw_text: str) -> list[dict]:
    """
    State-machine scan for dependencies.external[].{url, name, type}.

    The minimal YAML parser cannot handle 3-level deep nesting
    (top-level key -> sub-key -> block list items with sub-keys).
    This function bypasses that limitation by scanning the raw text
    directly and is used as a fallback when the parsed dict yields
    an empty external list.

    Returns list of dicts with keys: url, name (optional), type (optional).
    """
    items: list[dict] = []
    in_dependencies = False
    in_external     = False
    current: dict   = {}

    for line in raw_text.splitlines():
        # Skip blank lines and comments
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue

        indent = len(line) - len(line.lstrip())

        # ── Top-level key (indent 0) ──────────────────────────────────────
        if indent == 0:
            if current:
                items.append(current)
                current = {}
            in_external = False
            in_dependencies = bool(re.match(r'^dependencies\s*:', stripped))
            continue

        if not in_dependencies:
            continue

        # ── Depth-1 sub-key (indent 2-4, not a list item) ────────────────
        if indent <= 4 and not stripped.startswith("- "):
            if current:
                items.append(current)
                current = {}
            in_external = bool(re.match(r'^external\s*:', stripped))
            continue

        if not in_external:
            continue

        # ── Depth-2+ list item or continuation key ───────────────────────
        if stripped.startswith("- "):
            # New list item — save previous
            if current:
                items.append(current)
                current = {}
            rest = stripped[2:].strip()
            m = re.match(r'^(url|name|type)\s*:\s*(.*)', rest)
            if m:
                current[m.group(1)] = m.group(2).strip()
        else:
            # Continuation key of the current list item
            m = re.match(r'^(url|name|type)\s*:\s*(.*)', stripped)
            if m:
                current[m.group(1)] = m.group(2).strip()

    if current:
        items.append(current)

    # Only return items that have a URL (ignore malformed entries)
    return [item for item in items if item.get("url")]


# ---------------------------------------------------------------------------
# Layer 1 -- Review date staleness
# ---------------------------------------------------------------------------

def _get_last_reviewed(manifest: dict, skill_dir: Path) -> tuple[date | None, str]:
    """
    Return (last_reviewed_date, source).
    source: 'manifest' | 'git' | 'none'
    """
    meta = manifest.get("metadata", {})
    if isinstance(meta, dict):
        lr = meta.get("last_reviewed", "")
        if re.match(r"^\d{4}-\d{2}-\d{2}$", lr):
            try:
                return datetime.strptime(lr, "%Y-%m-%d").date(), "manifest"
            except ValueError:
                pass

    # Fallback: git log date of SKILL.md
    skill_md = skill_dir / "SKILL.md"
    if skill_md.exists():
        try:
            result = subprocess.run(
                ["git", "log", "-1", "--format=%ci", str(skill_md)],
                capture_output=True, text=True, timeout=5,
                cwd=str(skill_dir.parent.parent)
            )
            if result.returncode == 0 and result.stdout.strip():
                git_date_str = result.stdout.strip()[:10]
                return datetime.strptime(git_date_str, "%Y-%m-%d").date(), "git"
        except Exception:
            pass

    return None, "none"


def check_staleness_layer1(skill_dir: Path, manifest: dict) -> dict:
    """
    Layer 1: review date tracking.
    Returns dict with keys: status, days_since_review, interval, source, message
    status: 'fresh' | 'warn' | 'overdue' | 'unknown'
    """
    meta = manifest.get("metadata", {})
    interval = 90  # default
    if isinstance(meta, dict):
        try:
            interval = int(meta.get("review_interval_days", 90))
        except (ValueError, TypeError):
            interval = 90

    last_reviewed, source = _get_last_reviewed(manifest, skill_dir)
    today = date.today()

    if last_reviewed is None:
        return {
            "status":           "unknown",
            "days_since_review": None,
            "interval":          interval,
            "source":            "none",
            "message":           "No review date found (neither manifest nor git log)"
        }

    days_since = (today - last_reviewed).days

    if days_since > interval:
        msg = f"OVERDUE: {days_since} days since review (interval: {interval} days)"
        status = "overdue"
    elif days_since > interval - WARN_AHEAD_DAYS:
        msg = f"DUE SOON: {days_since}/{interval} days since review"
        status = "warn"
    else:
        msg = f"Fresh: {days_since}/{interval} days since review"
        status = "fresh"

    return {
        "status":           status,
        "days_since_review": days_since,
        "interval":          interval,
        "last_reviewed":     last_reviewed.isoformat(),
        "source":            source,
        "message":           msg
    }


# ---------------------------------------------------------------------------
# Layer 2 -- Dependency health (HTTP check)
# ---------------------------------------------------------------------------

def _check_url(url: str) -> tuple[bool, str]:
    """Return (reachable, status_message)."""
    try:
        req = Request(url, method="HEAD", headers={"User-Agent": "AI-OS/staleness-check/1.0"})
        with urlopen(req, timeout=HTTP_TIMEOUT) as resp:
            code = resp.getcode()
            return True, f"HTTP {code}"
    except HTTPError as e:
        # 4xx client errors = server reachable but rejected HEAD
        if 400 <= e.code < 500:
            return True, f"HTTP {e.code} (server reachable)"
        return False, f"HTTP {e.code}"
    except URLError as e:
        return False, f"URLError: {e.reason}"
    except Exception as e:
        return False, f"Error: {e}"


def check_staleness_layer2(manifest: dict, raw_text: str = "") -> dict:
    """
    Layer 2: HTTP check all URLs in dependencies.

    Parsing strategy (tried in order):
      1. Format A — parsed dict:  dependencies.external = [{url, name, type}, ...]
      2. Format B — flat list:    dependencies = [{url, name, type}, ...]
         (when minimal YAML parser flattens deeply nested blocks)
      3. Raw text fallback:       _extract_external_deps_raw() state-machine scan
         (handles 3-level YAML nesting that the dict parser cannot reach)

    Returns dict: {url: {name, type, reachable, status}}
    """
    deps = manifest.get("dependencies", {})
    results: dict = {}
    external: list = []

    if isinstance(deps, dict):
        # Format A: {external: [{url:...}, ...], ...}
        ext = deps.get("external", [])
        if isinstance(ext, list):
            external = [item for item in ext if isinstance(item, dict) and item.get("url")]
    elif isinstance(deps, list):
        # Format B: flat list from parser
        external = [item for item in deps if isinstance(item, dict) and item.get("url")]

    # Format C: raw text fallback (handles 3-level nesting)
    if not external and raw_text:
        external = _extract_external_deps_raw(raw_text)

    for item in external:
        url = item.get("url", "")
        if not url:
            continue
        reachable, status_msg = _check_url(url)
        results[url] = {
            "name":      item.get("name", ""),
            "type":      item.get("type", ""),
            "reachable": reachable,
            "status":    status_msg,
        }

    return results


# ---------------------------------------------------------------------------
# Single skill check
# ---------------------------------------------------------------------------

def check_skill(skill_dir: Path, check_deps: bool = False) -> dict:
    """Run all staleness checks for one skill."""
    manifest, _raw = _load_manifest(skill_dir)
    name = skill_dir.name

    result: dict = {
        "name":    name,
        "layer1":  check_staleness_layer1(skill_dir, manifest),
        "layer2":  None,
        "overall": "fresh",
    }

    if check_deps:
        result["layer2"] = check_staleness_layer2(manifest, _raw)

    # Determine overall status
    l1_status = result["layer1"]["status"]
    if l1_status == "overdue":
        result["overall"] = "overdue"
    elif l1_status in ("warn", "unknown"):
        result["overall"] = "warn"
    else:
        result["overall"] = "fresh"

    if result["layer2"]:
        any_down = any(
            not v["reachable"] for v in result["layer2"].values()
        )
        if any_down and result["overall"] != "overdue":
            result["overall"] = "dep_down"

    return result


# ---------------------------------------------------------------------------
# Human-readable output
# ---------------------------------------------------------------------------

STATUS_LABEL = {
    "fresh":   "FRESH  ",
    "warn":    "WARN   ",
    "overdue": "OVERDUE",
    "unknown": "UNKNOWN",
    "dep_down":"DEP-DOWN",
}


def print_result(result: dict) -> None:
    name   = result["name"]
    l1     = result["layer1"]
    l2     = result["layer2"]
    overal = STATUS_LABEL.get(result["overall"], result["overall"])

    print(f"\n[CHECK] {name}")
    print(f"        Overall : {overal}")
    print(f"        Layer 1 : {l1['message']}")
    if "last_reviewed" in l1:
        print(f"        Reviewed: {l1['last_reviewed']} (source: {l1['source']})")
    if l2 is not None:
        if not l2:
            print("        Layer 2 : No external dependencies defined")
        else:
            for url, info in l2.items():
                reach = "OK  " if info["reachable"] else "DOWN"
                name_str = f" ({info['name']})" if info["name"] else ""
                print(f"        Layer 2 : [{reach}] {url}{name_str} -- {info['status']}")


def print_summary(results: list[dict]) -> None:
    total   = len(results)
    fresh   = sum(1 for r in results if r["overall"] == "fresh")
    warn    = sum(1 for r in results if r["overall"] in ("warn", "unknown"))
    overdue = sum(1 for r in results if r["overall"] == "overdue")
    dep_dn  = sum(1 for r in results if r["overall"] == "dep_down")

    print("\n" + "=" * 55)
    print(f"  Skills checked  : {total}")
    print(f"  Fresh           : {fresh}")
    if warn:
        print(f"  Warn (due soon) : {warn}")
    if overdue:
        print(f"  Overdue         : {overdue}")
    if dep_dn:
        print(f"  Dep unreachable : {dep_dn}")


# ---------------------------------------------------------------------------
# Exit code resolution
# ---------------------------------------------------------------------------

def resolve_exit_code(results: list[dict]) -> int:
    """0=fresh, 1=overdue, 2=dep_down"""
    any_dep_down = any(r["overall"] == "dep_down" for r in results)
    any_overdue  = any(r["overall"] == "overdue"  for r in results)
    if any_dep_down:
        return 2
    if any_overdue:
        return 1
    return 0


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def discover_skills(path: Path) -> list[Path]:
    """Return list of skill directories."""
    if (path / "manifest.yaml").exists():
        return [path]
    dirs = sorted([
        d for d in path.iterdir()
        if d.is_dir() and (d / "manifest.yaml").exists()
        and not d.name.startswith(".")
    ])
    return dirs


def main() -> None:
    import argparse
    parser = argparse.ArgumentParser(description="AI-OS staleness checker v1.0")
    parser.add_argument("path",        help="Skill folder or skills/ directory")
    parser.add_argument("--check-deps", action="store_true",
                        help="Layer 2: HTTP check dependency URLs")
    parser.add_argument("--json",      action="store_true",
                        help="Output JSON instead of human-readable text")
    args = parser.parse_args()

    target = Path(args.path).resolve()
    if not target.exists():
        print(f"[ERROR] Path not found: {target}", file=sys.stderr)
        sys.exit(1)

    skill_dirs = discover_skills(target)
    if not skill_dirs:
        print(f"[ERROR] No skills found at: {target}", file=sys.stderr)
        sys.exit(1)

    results = []
    for sd in skill_dirs:
        r = check_skill(sd, check_deps=args.check_deps)
        results.append(r)

    if args.json:
        # Build clean JSON output
        out = {
            "summary": {
                "skills_checked": len(results),
                "fresh":   sum(1 for r in results if r["overall"] == "fresh"),
                "warn":    sum(1 for r in results if r["overall"] in ("warn", "unknown")),
                "overdue": sum(1 for r in results if r["overall"] == "overdue"),
                "dep_down":sum(1 for r in results if r["overall"] == "dep_down"),
            },
            "skills": {r["name"]: {
                "overall": r["overall"],
                "layer1":  r["layer1"],
                "layer2":  r["layer2"],
            } for r in results}
        }
        print(json.dumps(out, indent=2, default=str))
    else:
        for r in results:
            print_result(r)
        print_summary(results)

        # Print final verdict
        code = resolve_exit_code(results)
        print()
        if code == 0:
            print("[OK] All skills fresh.")
        elif code == 1:
            print("[WARN] One or more skills are overdue for review.")
        else:
            print("[WARN] One or more dependency URLs are unreachable.")

    sys.exit(resolve_exit_code(results))


if __name__ == "__main__":
    main()
