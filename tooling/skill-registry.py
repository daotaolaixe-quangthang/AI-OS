#!/usr/bin/env python3
"""
skill-registry.py v1.1 -- AI-OS Skill Registry CLI
Zero external dependencies -- pure Python stdlib only.

Commands:
  generate            Scan skills/ and write registry JSON + YAML mirrors
  list                List all skills (filterable by --tag, --status)
  search <query>      Search skills by name/description/tags/trigger_keywords
  info <skill-name>   Show full manifest details for a skill
  validate-all        Run validate-skill.py + security-scan.py on every skill
  stale               Report skills overdue for review

Usage:
  python tooling/skill-registry.py generate
  python tooling/skill-registry.py list
  python tooling/skill-registry.py list --tag proxy --status stable
  python tooling/skill-registry.py search mitmproxy
  python tooling/skill-registry.py search "intercept traffic"
  python tooling/skill-registry.py info mitmproxy-traffic-capture
  python tooling/skill-registry.py validate-all
  python tooling/skill-registry.py stale
  python tooling/skill-registry.py <command> --json
"""

import json
import re
import subprocess
import sys
from datetime import date, datetime
from pathlib import Path

# ---------------------------------------------------------------------------
REPO_ROOT    = Path(__file__).parent.parent
SKILLS_DIR   = REPO_ROOT / "skills"
REGISTRY_DIR = REPO_ROOT / "registry"
TOOLING      = REPO_ROOT / "tooling"

INDEX_JSON   = REGISTRY_DIR / "skills-index.json"
TAGS_JSON    = REGISTRY_DIR / "tags-index.json"
INDEX_YAML   = REGISTRY_DIR / "skills-index.yaml"
TAGS_YAML    = REGISTRY_DIR / "tags-index.yaml"


# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
# Shared YAML parser -- canonical source: tooling/_yaml_shared.py
# ---------------------------------------------------------------------------
from _yaml_shared import parse_yaml_minimal as _parse_yaml_minimal

def _load_manifest(skill_dir: Path) -> dict:
    p = skill_dir / "manifest.yaml"
    if not p.exists():
        return {}
    return _parse_yaml_minimal(p.read_text(encoding="utf-8", errors="replace"))


def _safe_print(msg: str) -> None:
    """ASCII-safe print for Windows cp1252."""
    print(msg.encode("ascii", errors="replace").decode("ascii"))


def _yaml_scalar(value) -> str:
    if value is None:
        return '""'
    text = str(value)
    if text == "":
        return '""'
    if any(ch in text for ch in [":", "#", "[", "]", "{", "}", ","]) or text.strip() != text:
        escaped = text.replace('"', '\\"')
        return f'"{escaped}"'
    return text


def _yaml_list(items: list[str], indent: int = 0) -> str:
    prefix = " " * indent
    if not items:
        return f"{prefix}[]"
    return "\n".join(f"{prefix}- {_yaml_scalar(item)}" for item in items)


def _build_skills_yaml(entries: list[dict]) -> str:
    lines = [
        "# skills-index.yaml",
        "# Human-readable mirror of registry/skills-index.json",
        "# ⚠️  Do NOT edit manually — regenerate with: python tooling/skill-registry.py generate",
        "# Primary machine format is JSON (skills-index.json)",
        "# YAML is provided as a convenient human-readable reference only.",
        "",
        "skills:",
    ]
    for entry in entries:
        lines.extend([
            f"  - name: {_yaml_scalar(entry.get('name', ''))}",
            f"    path: {_yaml_scalar(entry.get('path', ''))}",
            f"    version: {_yaml_scalar(entry.get('version', ''))}",
            f"    license: {_yaml_scalar(entry.get('license', ''))}",
            f"    activation: {_yaml_scalar(entry.get('activation', ''))}",
            f"    entrypoint: {_yaml_scalar(entry.get('entrypoint', ''))}",
            f"    description: >-",
            f"      {(entry.get('description', '') or '').strip()}",
            "    tags:",
            _yaml_list(entry.get("tags", []) or [], indent=6),
            "    platforms:",
            _yaml_list(entry.get("platforms", []) or [], indent=6),
            "    agent_compatibility:",
            _yaml_list(entry.get("agent_compatibility", []) or [], indent=6),
            f"    status: {_yaml_scalar(entry.get('status', ''))}",
            f"    last_reviewed: {_yaml_scalar(entry.get('last_reviewed', ''))}",
            f"    author: {_yaml_scalar(entry.get('author', ''))}",
            "    trigger_keywords:",
            _yaml_list(entry.get("trigger_keywords", []) or [], indent=6),
            "    trigger_contexts:",
            _yaml_list(entry.get("trigger_contexts", []) or [], indent=6),
            "",
        ])
    return "\n".join(lines).rstrip() + "\n"


def _build_tags_yaml(tag_map: dict[str, list[str]]) -> str:
    lines = [
        "# tags-index.yaml",
        "# Human-readable mirror of registry/tags-index.json",
        "# ⚠️  Do NOT edit manually — regenerate with: python tooling/skill-registry.py generate",
        "",
        "tags:",
    ]
    for tag in sorted(tag_map):
        lines.append(f"  {_yaml_scalar(tag)}:")
        lines.append("    skills:")
        lines.append(_yaml_list(tag_map[tag], indent=6))
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


# ---------------------------------------------------------------------------
# Registry build helpers
# ---------------------------------------------------------------------------

def _build_entry(skill_dir: Path) -> dict | None:
    m = _load_manifest(skill_dir)
    if not m:
        return None
    meta = m.get("metadata", {}) or {}
    return {
        "name":              m.get("name", skill_dir.name),
        "path":              f"skills/{skill_dir.name}",
        "version":           m.get("version", "0.0.0"),
        "license":           m.get("license", ""),
        "activation":        m.get("activation", ""),
        "description":       (m.get("description", "") or "").strip()[:200],
        "tags":              m.get("tags", []) or [],
        "platforms":         m.get("platforms", []) or [],
        "agent_compatibility": m.get("agent_compatibility", []) or [],
        "status":            m.get("status", "unknown"),
        "entrypoint":        m.get("entrypoint", "SKILL.md"),
        "last_reviewed":     meta.get("last_reviewed", ""),
        "author":            meta.get("author", ""),
        "indexed_at":        date.today().isoformat(),
        # Phase-4 additions — trigger discoverability
        "trigger_keywords":  m.get("trigger_keywords", []) or [],
        "trigger_contexts":  m.get("trigger_contexts", []) or [],
    }


def _discover_skills() -> list[Path]:
    if not SKILLS_DIR.exists():
        return []
    return sorted([
        d for d in SKILLS_DIR.iterdir()
        if d.is_dir() and (d / "manifest.yaml").exists()
        and not d.name.startswith(".")
    ])


def _load_index() -> list[dict]:
    """Load registry JSON; fall back to scanning skills/ live."""
    if INDEX_JSON.exists():
        try:
            data = json.loads(INDEX_JSON.read_text(encoding="utf-8"))
            entries = data.get("skills", [])
            # Staleness guard: if first entry lacks trigger_keywords, index is
            # pre-Phase-4.  Warn and fall through to live scan so search works.
            if entries and "trigger_keywords" not in entries[0]:
                import sys as _sys
                _sys.stderr.write(
                    "[WARN] registry/skills-index.json is stale (missing trigger_keywords).\n"
                    "       Run: python tooling/skill-registry.py generate\n"
                )
                raise ValueError("stale index")
            return entries
        except Exception:
            pass
    # live scan fallback
    entries = []
    for sd in _discover_skills():
        e = _build_entry(sd)
        if e:
            entries.append(e)
    return entries


# ---------------------------------------------------------------------------
# Command: generate
# ---------------------------------------------------------------------------

def cmd_generate(args: list[str]) -> int:
    dry_run = "--dry-run" in args
    as_json = "--json"    in args

    skill_dirs = _discover_skills()
    if not skill_dirs:
        _safe_print(f"[ERROR] No skills found in: {SKILLS_DIR}")
        return 1

    entries = []
    for sd in skill_dirs:
        e = _build_entry(sd)
        if e:
            entries.append(e)
            if not as_json:
                _safe_print(f"  [+] {e['name']} v{e['version']} [{e['status']}]")
        else:
            _safe_print(f"  [SKIP] {sd.name} -- no valid manifest.yaml")

    # Build tag index
    tag_map: dict = {}
    for e in entries:
        for t in (e.get("tags") or []):
            tag_map.setdefault(t, []).append(e["name"])

    index_data = {
        "_meta": {
            "generated_by": "tooling/skill-registry.py",
            "generated_at": date.today().isoformat(),
            "total":        len(entries),
        },
        "skills": entries,
    }
    tags_data = {
        "_meta": {"generated_at": date.today().isoformat()},
        "tags":  tag_map,
    }

    if dry_run:
        if as_json:
            print(json.dumps(index_data, indent=2))
        else:
            _safe_print(f"[DRY] Would write {len(entries)} skill(s) to {INDEX_JSON}")
            _safe_print(f"[DRY] Would write {len(tag_map)} tag(s)  to {TAGS_JSON}")
        return 0

    REGISTRY_DIR.mkdir(parents=True, exist_ok=True)
    INDEX_JSON.write_text(json.dumps(index_data, indent=2, ensure_ascii=True), encoding="utf-8")
    TAGS_JSON.write_text(json.dumps(tags_data, indent=2, ensure_ascii=True), encoding="utf-8")
    INDEX_YAML.write_text(_build_skills_yaml(entries), encoding="utf-8")
    TAGS_YAML.write_text(_build_tags_yaml(tag_map), encoding="utf-8")

    if as_json:
        print(json.dumps({
            "written": [str(INDEX_JSON), str(TAGS_JSON), str(INDEX_YAML), str(TAGS_YAML)],
            "skills": len(entries),
            "tags": len(tag_map),
        }))
    else:
        _safe_print(f"\n[OK] Registry written:")
        _safe_print(f"     {INDEX_JSON}  ({len(entries)} skills)")
        _safe_print(f"     {TAGS_JSON}  ({len(tag_map)} tags)")
        _safe_print(f"     {INDEX_YAML}  (mirror)")
        _safe_print(f"     {TAGS_YAML}  (mirror)")
    return 0


# ---------------------------------------------------------------------------
# Command: list
# ---------------------------------------------------------------------------

def cmd_list(args: list[str]) -> int:
    as_json   = "--json"   in args
    tag_filt  = _arg_value(args, "--tag")
    stat_filt = _arg_value(args, "--status")

    entries = _load_index()

    if tag_filt:
        entries = [e for e in entries if tag_filt in (e.get("tags") or [])]
    if stat_filt:
        entries = [e for e in entries if e.get("status") == stat_filt]

    if as_json:
        print(json.dumps({"count": len(entries), "skills": entries}, indent=2))
        return 0

    if not entries:
        _safe_print("[INFO] No skills found matching filters.")
        return 0

    _safe_print(f"\n{'NAME':<35} {'VERSION':<10} {'STATUS':<10} {'ACTIVATION'}")
    _safe_print("-" * 75)
    for e in entries:
        name   = e.get("name", "")[:34]
        ver    = e.get("version", "")[:9]
        status = e.get("status", "")[:9]
        act    = e.get("activation", "")
        _safe_print(f"  {name:<33} {ver:<10} {status:<10} {act}")
    _safe_print(f"\nTotal: {len(entries)} skill(s)")
    return 0


# ---------------------------------------------------------------------------
# Command: search
# ---------------------------------------------------------------------------

def cmd_search(args: list[str]) -> int:
    # First non-flag arg is the query
    query   = next((a for a in args if not a.startswith("-")), "")
    as_json = "--json" in args

    if not query:
        _safe_print("[ERROR] search requires a query string.")
        _safe_print("  Usage: skill-registry.py search <query>")
        return 1

    entries  = _load_index()
    q        = query.lower()
    results  = []
    for e in entries:
        haystack = " ".join([
            e.get("name", ""),
            e.get("description", ""),
            " ".join(e.get("tags", []) or []),
            e.get("activation", ""),
            " ".join(e.get("trigger_keywords", []) or []),   # Phase-4
            " ".join(e.get("trigger_contexts", []) or []),   # Phase-4
        ]).lower()
        if q in haystack:
            results.append(e)

    if as_json:
        print(json.dumps({"query": query, "count": len(results), "skills": results}, indent=2))
        return 0

    _safe_print(f"\nSearch: '{query}'  --  {len(results)} result(s)\n")
    for e in results:
        _safe_print(f"  {e.get('name','')}  v{e.get('version','')}  [{e.get('status','')}]")
        _safe_print(f"    {e.get('activation','')}  --  {e.get('description','')[:80]}")
        tags = ", ".join(e.get("tags", []) or [])
        if tags:
            _safe_print(f"    Tags: {tags}")
        kws = ", ".join(e.get("trigger_keywords", []) or [])
        if kws:
            _safe_print(f"    Keywords: {kws}")
        _safe_print("")
    return 0


# ---------------------------------------------------------------------------
# Command: info
# ---------------------------------------------------------------------------

def cmd_info(args: list[str]) -> int:
    skill_name = next((a for a in args if not a.startswith("-")), "")
    as_json    = "--json" in args

    if not skill_name:
        _safe_print("[ERROR] info requires a skill name.")
        _safe_print("  Usage: skill-registry.py info <skill-name>")
        return 1

    # Load from live manifest (most up-to-date)
    skill_dir = SKILLS_DIR / skill_name
    if not skill_dir.exists():
        _safe_print(f"[ERROR] Skill not found: {skill_dir}")
        return 1

    manifest = _load_manifest(skill_dir)
    if not manifest:
        _safe_print(f"[ERROR] No valid manifest.yaml for: {skill_name}")
        return 1

    if as_json:
        print(json.dumps(manifest, indent=2, default=str))
        return 0

    _safe_print(f"\n{'='*55}")
    _safe_print(f"  Skill: {manifest.get('name','')}")
    _safe_print(f"{'='*55}")
    fields = [
        ("version",     "version"),
        ("license",     "license"),
        ("activation",  "activation"),
        ("status",      "status"),
        ("entrypoint",  "entrypoint"),
        ("platforms",   "platforms"),
        ("agent_compat","agent_compatibility"),
        ("tags",        "tags"),
    ]
    for label, key in fields:
        val = manifest.get(key, "")
        if isinstance(val, list):
            val = ", ".join(str(v) for v in val)
        if val:
            _safe_print(f"  {label:<14}: {val}")
    desc = (manifest.get("description", "") or "").strip()
    if desc:
        _safe_print(f"\n  Description:\n    {desc[:200]}")
    # Phase-4: show trigger discoverability fields
    kws = manifest.get("trigger_keywords", []) or []
    if kws:
        _safe_print(f"\n  Trigger keywords:")
        for kw in kws:
            _safe_print(f"    - {kw}")
    ctxs = manifest.get("trigger_contexts", []) or []
    if ctxs:
        _safe_print(f"\n  Trigger contexts:")
        for ctx in ctxs:
            _safe_print(f"    - {ctx[:100]}")
    meta = manifest.get("metadata", {}) or {}
    if isinstance(meta, dict) and meta:
        _safe_print(f"\n  Metadata:")
        for mk, mv in meta.items():
            _safe_print(f"    {mk:<20}: {mv}")
    _safe_print("")
    return 0


# ---------------------------------------------------------------------------
# Command: validate-all
# ---------------------------------------------------------------------------

def cmd_validate_all(args: list[str]) -> int:
    as_json = "--json" in args
    skills  = _discover_skills()

    if not skills:
        _safe_print(f"[ERROR] No skills found in: {SKILLS_DIR}")
        return 1

    validate_script = TOOLING / "validate-skill.py"
    security_script = TOOLING / "security-scan.py"

    results: dict = {}
    overall_ok = True

    for sd in skills:
        name = sd.name
        res: dict = {"validate": None, "security": None}

        for label, script in [("validate", validate_script), ("security", security_script)]:
            if not script.exists():
                res[label] = {"ok": False, "error": f"{script.name} not found"}
                continue
            try:
                r = subprocess.run(
                    [sys.executable, str(script), str(sd), "--json"],
                    capture_output=True, text=True, encoding="utf-8", errors="replace"
                )
                try:
                    j = json.loads(r.stdout)
                except Exception:
                    j = {}
                res[label] = {"ok": r.returncode == 0, "data": j}
                if r.returncode != 0:
                    overall_ok = False
            except Exception as exc:
                res[label] = {"ok": False, "error": str(exc)}
                overall_ok = False

        results[name] = res

    if as_json:
        out = {
            "overall_ok": overall_ok,
            "skills":     results,
        }
        print(json.dumps(out, indent=2))
        return 0 if overall_ok else 1

    _safe_print("\n[VALIDATE-ALL]\n")
    for name, res in results.items():
        v_ok  = res["validate"]["ok"] if res["validate"] else False
        s_ok  = res["security"]["ok"] if res["security"] else False
        v_sym = "PASS" if v_ok else "FAIL"
        s_sym = "PASS" if s_ok else "FAIL"
        _safe_print(f"  {name}")
        _safe_print(f"    validate-skill : [{v_sym}]")
        _safe_print(f"    security-scan  : [{s_sym}]")

    _safe_print(f"\nTotal skills: {len(results)}")
    if overall_ok:
        _safe_print("[OK] All skills passed validation.")
    else:
        _safe_print("[FAIL] One or more skills failed validation.")
    return 0 if overall_ok else 1


# ---------------------------------------------------------------------------
# Command: stale
# ---------------------------------------------------------------------------

def cmd_stale(args: list[str]) -> int:
    as_json    = "--json"       in args
    check_deps = "--check-deps" in args

    stale_script = TOOLING / "staleness-check.py"
    if not stale_script.exists():
        _safe_print(f"[ERROR] staleness-check.py not found at {stale_script}")
        return 1

    skill_dirs = _discover_skills()
    if not skill_dirs:
        _safe_print(f"[ERROR] No skills found in: {SKILLS_DIR}")
        return 1

    cmd = [sys.executable, str(stale_script), str(SKILLS_DIR)]
    if check_deps:
        cmd.append("--check-deps")
    if as_json:
        cmd.append("--json")

    try:
        r = subprocess.run(cmd, capture_output=False, text=True)
        return r.returncode
    except Exception as exc:
        _safe_print(f"[ERROR] Could not run staleness-check.py: {exc}")
        return 1


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _arg_value(args: list[str], flag: str) -> str:
    """Return value after --flag, or ''."""
    try:
        idx = args.index(flag)
        return args[idx + 1] if idx + 1 < len(args) else ""
    except ValueError:
        return ""


# ---------------------------------------------------------------------------
# Main dispatch
# ---------------------------------------------------------------------------

COMMANDS = {
    "generate":     cmd_generate,
    "list":         cmd_list,
    "search":       cmd_search,
    "info":         cmd_info,
    "validate-all": cmd_validate_all,
    "stale":        cmd_stale,
}

HELP_TEXT = """\
skill-registry.py v1.1 -- AI-OS Skill Registry CLI

Commands:
  generate                     Scan skills/ and write registry JSON + YAML mirrors
  list [--tag TAG] [--status S] List skills (filterable)
  search <query>               Search by name/description/tags/trigger_keywords
  info <skill-name>            Show full manifest details
  validate-all                 Run validate + security scan on all skills
  stale [--check-deps]         Report overdue skills

Global flags:
  --json                       Output JSON (all commands)
  --dry-run                    Preview without writing (generate)
"""

def main() -> None:
    args = sys.argv[1:]

    if not args or args[0] in ("-h", "--help"):
        print(HELP_TEXT)
        sys.exit(0)

    cmd = args[0]
    rest = args[1:]

    if cmd not in COMMANDS:
        _safe_print(f"[ERROR] Unknown command: '{cmd}'")
        _safe_print(f"  Available: {', '.join(COMMANDS)}")
        sys.exit(1)

    code = COMMANDS[cmd](rest)
    sys.exit(code)


if __name__ == "__main__":
    main()
