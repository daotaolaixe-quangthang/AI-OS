#!/usr/bin/env python3
"""
validate-skill.py  v2.1 — AI-OS Skill Module Validator
=======================================================
Zero external dependencies — pure Python stdlib only (no PyYAML required).

Usage:
    python tooling/validate-skill.py skills/<skill-name>
    python tooling/validate-skill.py skills/<skill-name> --json
    python tooling/validate-skill.py skills/               (validate all skills)
    python tooling/validate-skill.py skills/ --json

Exit codes:
    0  Valid  (0 errors; warnings are non-blocking)
    1  Invalid (1+ errors found)
"""

import json
import re
import sys
from pathlib import Path

# ── Repo layout ───────────────────────────────────────────────────────────────
REPO_ROOT = Path(__file__).parent.parent
SKILLS_DIR = REPO_ROOT / "skills"

# ── Folder-contract: required files & dirs ────────────────────────────────────
REQUIRED_FILES = [
    "SKILL.md",
    "manifest.yaml",
    "README.md",
    "CHANGELOG.md",
    "references/output-schema.md",
    "rules/safety.md",
]

REQUIRED_DIRS = ["agents", "rules", "workflows", "references"]

REQUIRED_AGENTS = ["claude", "google-antigravity"]
RECOMMENDED_AGENTS = ["cline", "continue", "codex"]

# ── Manifest required top-level keys ─────────────────────────────────────────
REQUIRED_MANIFEST_KEYS = [
    "name", "version", "description", "entrypoint", "readme",
    "tags", "platforms", "agent_compatibility", "recommended_files",
    "inputs", "outputs", "dependencies", "entry_workflows", "status",
]

VALID_STATUSES = {"planned", "draft", "stable", "deprecated"}

# ── Regex patterns ────────────────────────────────────────────────────────────
SEMVER_RE        = re.compile(r"^\d+\.\d+\.\d+$")
NAME_RE          = re.compile(r"^[a-z0-9]([a-z0-9-]*[a-z0-9])?$")
CONSEC_HYPHEN_RE = re.compile(r"--")
DATE_RE          = re.compile(r"^\d{4}-\d{2}-\d{2}$")
ACTIVATION_RE    = re.compile(r"^/[a-z][a-z0-9-]*$")
MD_LINK_RE       = re.compile(r"\[([^\]]*)\]\(([^)]+)\)")

# ── Limits ────────────────────────────────────────────────────────────────────
SKILL_MD_WARN_LINES = 300     # AI-OS recommendation  → warning
SKILL_MD_MAX_LINES  = 500     # Open-standard hard limit → error
DESC_MAX_CHARS      = 1024    # Open-standard limit for description
DESC_MIN_CHARS      = 100     # skill-builder best practice: too short = poor triggering

# ── Invocation-quality constants ──────────────────────────────────────────────
# Phrases that indicate a WHEN-style description (trigger-focused)
WHEN_TRIGGER_PHRASES = [
    "use when", "use this skill when", "invoke when", "invoke this skill when",
    "triggers when", "call when", "activate when", "use for", "apply when",
]

# File names too generic to be intention-revealing
GENERIC_FILENAMES = {
    "reference.md", "helpers.md", "utils.md", "docs.md",
    "notes.md", "info.md", "config.md", "data.md", "guide.md", "misc.md",
}


# ── Shared YAML parser ──────────────────────────────────────────────────────────
# Canonical parser lives in tooling/_yaml_shared.py (handles 3-level YAML nesting).
# Zero external dependencies -- pure Python stdlib only.
from _yaml_shared import parse_yaml_minimal as _parse_yaml_minimal  # noqa: E402


def _parse_frontmatter(content: str) -> tuple[str | None, str]:
    """
    Extract YAML frontmatter and body from a SKILL.md file.

    Returns:
        (frontmatter_text, body_text)  — frontmatter_text is None if absent.
    """
    if not content.startswith("---"):
        return None, content
    closing = content.find("---", 3)
    if closing == -1:
        return None, content
    frontmatter = content[3:closing].strip()
    body = content[closing + 3:].strip()
    return frontmatter, body


def _extract_local_links(body: str) -> list[str]:
    """Return relative file paths from [text](path) markdown links in body."""
    paths: list[str] = []
    for m in MD_LINK_RE.finditer(body):
        target = m.group(2).strip()
        if target.startswith(("http://", "https://", "mailto:", "#")):
            continue
        if "#" in target:
            target = target.split("#")[0]
        if target:
            paths.append(target)
    return paths


# ══════════════════════════════════════════════════════════════════════════════
# Core validation logic
# ══════════════════════════════════════════════════════════════════════════════

def validate_skill(skill_dir: Path) -> dict:
    """
    Validate a single skill directory against the AI-OS folder contract.

    Returns:
        {"valid": bool, "errors": [...], "warnings": [...]}
    """
    errors:   list[str] = []
    warnings: list[str] = []
    name = skill_dir.name

    # ── [1] Required files ────────────────────────────────────────────────────
    for f in REQUIRED_FILES:
        if not (skill_dir / f).exists():
            errors.append(f"Missing required file: {f}")

    # ── [2] Required directories ──────────────────────────────────────────────
    for d in REQUIRED_DIRS:
        if not (skill_dir / d).is_dir():
            errors.append(f"Missing required directory: {d}/")

    # ── [3] Agent adapters ────────────────────────────────────────────────────
    agents_dir = skill_dir / "agents"
    if agents_dir.is_dir():
        for agent in REQUIRED_AGENTS:
            if not (agents_dir / f"{agent}.md").exists():
                errors.append(f"Missing required agent adapter: agents/{agent}.md")
        for agent in RECOMMENDED_AGENTS:
            if not (agents_dir / f"{agent}.md").exists():
                warnings.append(f"Missing recommended agent adapter: agents/{agent}.md")

    # ── [4] manifest.yaml ─────────────────────────────────────────────────────
    manifest_path = skill_dir / "manifest.yaml"
    manifest: dict = {}

    if manifest_path.exists():
        try:
            raw = manifest_path.read_text(encoding="utf-8")
            manifest = _parse_yaml_minimal(raw)
        except Exception as exc:
            errors.append(f"manifest.yaml could not be parsed: {exc}")

        # [4a] Required top-level keys
        for key in REQUIRED_MANIFEST_KEYS:
            if key not in manifest:
                errors.append(f"manifest.yaml missing required key: '{key}'")

        # [4b] name — format + consecutive hyphens + matches folder
        m_name = manifest.get("name", "")
        if isinstance(m_name, str) and m_name:
            if not NAME_RE.match(m_name):
                errors.append(
                    f"manifest 'name' must be lowercase letters/numbers/hyphens only "
                    f"(found: '{m_name}')"
                )
            elif CONSEC_HYPHEN_RE.search(m_name):
                errors.append(
                    f"manifest 'name' must not contain consecutive hyphens (found: '{m_name}')"
                )
            elif m_name != name:
                errors.append(
                    f"manifest 'name' ({m_name}) does not match folder name ({name})"
                )

        # [4c] version — semver
        m_ver = manifest.get("version", "")
        if isinstance(m_ver, str) and m_ver:
            if not SEMVER_RE.match(m_ver):
                errors.append(f"manifest 'version' must be semver X.Y.Z (found: '{m_ver}')")

        # [4d] entrypoint
        #   Cleaner form: error if key exists AND value != "SKILL.md".
        #   (Covering explicit null too: entrypoint: null would also fail.)
        if "entrypoint" in manifest and manifest.get("entrypoint") != "SKILL.md":
            errors.append(
                f"manifest 'entrypoint' must be 'SKILL.md' (found: '{manifest.get('entrypoint')}')"
            )

        # [4e] status
        m_status = manifest.get("status", "")
        if m_status and m_status not in VALID_STATUSES:
            errors.append(
                f"manifest 'status' must be one of {sorted(VALID_STATUSES)} (found: '{m_status}')"
            )

        # [4f] tags — non-empty list
        m_tags = manifest.get("tags")
        if m_tags is not None and (not isinstance(m_tags, list) or len(m_tags) == 0):
            errors.append("manifest 'tags' must be a non-empty list")

        # [4g] agent_compatibility — non-empty list
        m_compat = manifest.get("agent_compatibility")
        if m_compat is not None and (not isinstance(m_compat, list) or len(m_compat) == 0):
            errors.append("manifest 'agent_compatibility' must be a non-empty list")

        # [4h] description length ≤ 1024
        m_desc = manifest.get("description", "")
        if isinstance(m_desc, str) and len(m_desc) > DESC_MAX_CHARS:
            errors.append(
                f"manifest 'description' exceeds {DESC_MAX_CHARS} chars (found: {len(m_desc)})"
            )

        # [4h-A] description WHEN pattern (skill-builder best practice)
        if isinstance(m_desc, str) and m_desc:
            has_when = any(t in m_desc.lower() for t in WHEN_TRIGGER_PHRASES)
            if not has_when:
                warnings.append(
                    "manifest 'description' should explain WHEN to invoke, not just WHAT it does. "
                    "Start with 'Use this skill when...' for better agent triggering accuracy."
                )

        # [4h-B] description minimum length
        if isinstance(m_desc, str) and 0 < len(m_desc) < DESC_MIN_CHARS:
            warnings.append(
                f"manifest 'description' too short ({len(m_desc)} chars). "
                f"Add WHEN triggers, keywords and concrete use cases (recommended: 150+ chars)."
            )

        # ── New v2.0.0 fields (warn-only during transition period) ──────────────
        # Design decision: schema v2.0.0 declares 'license' and 'activation' as
        # required, but the validator treats them as WARNINGS (not errors) to allow
        # gradual adoption without blocking existing v1.x skills that predate v2.0.
        # Once all skills are migrated, these can be promoted to errors.

        # [4i] license
        if "license" not in manifest:
            warnings.append("manifest missing 'license' field (add: license: MIT)")

        # [4j] activation
        if "activation" not in manifest:
            warnings.append(
                "manifest missing 'activation' field (add: activation: /skill-name)"
            )
        else:
            m_act = manifest.get("activation", "")
            if isinstance(m_act, str) and not ACTIVATION_RE.match(m_act):
                warnings.append(
                    f"manifest 'activation' should match /skill-name format (found: '{m_act}')"
                )

        # [4k] metadata sub-fields
        m_meta = manifest.get("metadata")
        if not isinstance(m_meta, dict):
            warnings.append(
                "manifest missing 'metadata' block "
                "(add: author, created, last_reviewed, review_interval_days)"
            )
        else:
            if not m_meta.get("author"):
                warnings.append("manifest 'metadata.author' is missing")

            for date_field in ("created", "last_reviewed"):
                date_val = str(m_meta.get(date_field, "")).strip()
                if not date_val:
                    warnings.append(
                        f"manifest 'metadata.{date_field}' is missing (add: YYYY-MM-DD)"
                    )
                elif not DATE_RE.match(date_val):
                    warnings.append(
                        f"manifest 'metadata.{date_field}' should be YYYY-MM-DD "
                        f"(found: '{date_val}')"
                    )

            interval = m_meta.get("review_interval_days", "")
            if not interval:
                warnings.append(
                    "manifest 'metadata.review_interval_days' is missing (recommended: 90)"
                )
            else:
                try:
                    int(str(interval).strip())
                except ValueError:
                    warnings.append(
                        f"manifest 'metadata.review_interval_days' must be an integer "
                        f"(found: '{interval}')"
                    )

        # [4l] trigger_keywords (skill-builder best practice — Check C)
        m_kw = manifest.get("trigger_keywords")
        if m_kw is None:
            warnings.append(
                "manifest missing 'trigger_keywords' list. "
                "Add 3+ keywords/phrases users might say to invoke this skill "
                "(e.g., 'capture traffic', 'intercept requests', 'mitmproxy')."
            )
        elif not isinstance(m_kw, list):
            warnings.append("manifest 'trigger_keywords' must be a list")
        elif len(m_kw) < 3:
            warnings.append(
                f"manifest 'trigger_keywords' has {len(m_kw)} item(s); recommend 3+ "
                "distinct keywords for reliable agent invocation."
            )

        # [4m] trigger_contexts (Check H — warn-only)
        m_ctx = manifest.get("trigger_contexts")
        if m_ctx is None:
            warnings.append(
                "manifest missing 'trigger_contexts' list. "
                "Add 2+ concrete scenario descriptions so agents know WHEN "
                "to invoke this skill (e.g., 'user asks to intercept HTTP traffic')."
            )
        elif not isinstance(m_ctx, list):
            warnings.append("manifest 'trigger_contexts' must be a list")
        elif len(m_ctx) < 2:
            warnings.append(
                f"manifest 'trigger_contexts' has {len(m_ctx)} item(s); recommend 2+ "
                "concrete scenario descriptions for accurate agent invocation."
            )

    # ── [5] SKILL.md ──────────────────────────────────────────────────────────
    skill_md_path = skill_dir / "SKILL.md"
    if skill_md_path.exists():
        try:
            content = skill_md_path.read_text(encoding="utf-8")
        except Exception as exc:
            errors.append(f"SKILL.md could not be read: {exc}")
            content = ""

        lines = content.splitlines()
        total_lines = len(lines)

        # [5a] Line count
        if total_lines > SKILL_MD_MAX_LINES:
            errors.append(
                f"SKILL.md exceeds hard limit: {total_lines} lines "
                f"(max {SKILL_MD_MAX_LINES}) — move content to references/"
            )
        elif total_lines > SKILL_MD_WARN_LINES:
            warnings.append(
                f"SKILL.md is long: {total_lines} lines "
                f"(recommended max: {SKILL_MD_WARN_LINES}) — consider moving content to references/"
            )

        # [5b] Required sections
        # Guard: skip if file was unreadable (content == "") to prevent false errors.
        if content and "# Objective" not in content:
            errors.append("SKILL.md missing '# Objective' section")
        if content and "# Read Order" not in content:
            errors.append("SKILL.md missing '# Read Order' section")

        # [5b-D] Trigger section has 2+ natural language bullet points (Check D)
        trigger_idx = content.find("## Trigger")
        if trigger_idx != -1:
            # Find the earliest heading after the trigger section.
            # SKILL.md uses single-# headings (# Objective, # Read Order, etc.) so
            # we must search BOTH \n# (h1) and \n## (h2 sibling) and take the minimum.
            # Without this, \n## alone never matches and the snippet spans the whole doc.
            next_h1 = content.find("\n# ",  trigger_idx + 10)  # next h1 heading
            next_h2 = content.find("\n## ", trigger_idx + 10)  # next h2 heading
            bounds  = [x for x in [next_h1, next_h2] if x != -1]
            next_section = min(bounds) if bounds else -1
            trigger_snippet = (
                content[trigger_idx:next_section]
                if next_section != -1
                else content[trigger_idx:]
            )
            # Count lines starting with '- ' that are NOT code-block bullets ('- `')
            bullet_count = sum(
                1 for ln in trigger_snippet.splitlines()
                if ln.strip().startswith("- ") and not ln.strip().startswith("- `")
            )
            if bullet_count < 2:
                warnings.append(
                    "SKILL.md '## Trigger' section has fewer than 2 natural-language entry "
                    "points. Add phrases users might say to invoke this skill "
                    "(e.g., '- \"help me capture HTTP traffic\"')."
                )

        # [5c] Frontmatter
        frontmatter_text, body = _parse_frontmatter(content)

        if frontmatter_text is None:
            warnings.append(
                "SKILL.md missing YAML frontmatter block "
                "(add --- block with name, license, activation, metadata)"
            )
        else:
            fm = _parse_yaml_minimal(frontmatter_text)

            # [5d] Slash invocation header
            if body and not body.lstrip().startswith(f"# /{name}"):
                warnings.append(
                    f"SKILL.md body should start with '# /{name} — ...' "
                    f"(slash invocation trigger for agents)"
                )

            # [5e] Frontmatter fields
            for fm_field in ("license", "activation", "metadata"):
                if fm_field not in fm:
                    warnings.append(f"SKILL.md frontmatter missing '{fm_field}' field")

            # [5f] Local file references exist
            if body:
                for link_path in _extract_local_links(body):
                    if not (skill_dir / link_path).exists():
                        warnings.append(
                            f"SKILL.md references non-existent file: '{link_path}'"
                        )

        # [5g] Progressive disclosure: Load When column (Check G)
        if content and "load when" not in content.lower():
            warnings.append(
                "SKILL.md Reference Files table missing 'Load When' column. "
                "Specifying when to load each file reduces unnecessary context usage."
            )

    # ── [6] workflows/ ────────────────────────────────────────────────────────
    workflows_dir = skill_dir / "workflows"
    if workflows_dir.is_dir():
        if len(list(workflows_dir.glob("*.md"))) < 1:
            errors.append("workflows/ must contain at least one .md file")

    # ── [7] tests/ ────────────────────────────────────────────────────────────
    tests_dir = skill_dir / "tests"
    if tests_dir.is_dir():
        if not list(tests_dir.glob("smoke.*")):
            warnings.append("tests/ should contain smoke.py or smoke.sh")

    # ── [8] examples/ ─────────────────────────────────────────────────────────
    examples_dir = skill_dir / "examples"
    if examples_dir.is_dir():
        ex_files = [f for f in examples_dir.iterdir() if not f.name.startswith(".")]
        if not ex_files:
            warnings.append("examples/ should contain at least one example file")

    # ── [8b] evals/ — invocation quality tests (Check F) ──────────────────────
    evals_dir = skill_dir / "evals"
    if not evals_dir.is_dir():
        warnings.append(
            "Missing 'evals/' directory. Add evals/evals.json with test prompts "
            "for invocation quality tracking."
        )
    elif not (evals_dir / "evals.json").exists():
        warnings.append("evals/ directory exists but missing evals.json")
    else:
        try:
            evals_data = json.loads((evals_dir / "evals.json").read_text(encoding="utf-8"))
            evals_list = evals_data.get("evals", [])
            has_negative = any(not e.get("should_trigger", True) for e in evals_list)
            if not has_negative:
                warnings.append(
                    "evals/evals.json has no near-miss negative test (should_trigger: false). "
                    "Add at least 1 to prevent over-invocation."
                )
        except Exception as exc:
            warnings.append(f"evals/evals.json could not be parsed as JSON: {exc}")

    # ── [9] intention-revealing file names (skill-builder Check E) ────────────
    for check_subdir in ("references", "workflows", "agents"):
        d = skill_dir / check_subdir
        if d.is_dir():
            for f in d.glob("*.md"):
                if f.name.lower() in GENERIC_FILENAMES:
                    warnings.append(
                        f"Generic filename '{check_subdir}/{f.name}' detected. "
                        f"Use intention-revealing names that describe the content "
                        f"(e.g., 'mitmproxy-cert-setup.md', 'windows-proxy-config.md')."
                    )

    return {
        "valid":    len(errors) == 0,
        "errors":   errors,
        "warnings": warnings,
    }


# ══════════════════════════════════════════════════════════════════════════════
# Output formatters
# ══════════════════════════════════════════════════════════════════════════════

def _print_human(result: dict, label: str) -> None:
    status = "VALID" if result["valid"] else "INVALID"
    print(f"\n[CHECK] {label}")
    print(f"        Status  : {status}")

    if result["errors"]:
        print(f"\n  Errors ({len(result['errors'])}):")
        for e in result["errors"]:
            print(f"    [ERROR] {e}")

    if result["warnings"]:
        print(f"\n  Warnings ({len(result['warnings'])}):")
        for w in result["warnings"]:
            print(f"    [WARN]  {w}")

    if not result["errors"] and not result["warnings"]:
        print("        All checks passed.")
    elif not result["errors"]:
        print(f"\n        Passed ({len(result['warnings'])} warning(s))")
    else:
        print(
            f"\n        Failed — {len(result['errors'])} error(s), "
            f"{len(result['warnings'])} warning(s)"
        )


# ══════════════════════════════════════════════════════════════════════════════
# CLI entry point
# ══════════════════════════════════════════════════════════════════════════════

def main() -> None:
    if len(sys.argv) < 2:
        print(
            "Usage:\n"
            "  python tooling/validate-skill.py skills/<skill-name>\n"
            "  python tooling/validate-skill.py skills/<skill-name> --json\n"
            "  python tooling/validate-skill.py skills/\n"
            "  python tooling/validate-skill.py skills/ --json\n"
            "\nExit codes: 0 = valid (no errors)  |  1 = invalid (errors found)",
            file=sys.stderr,
        )
        sys.exit(1)

    target   = Path(sys.argv[1])
    use_json = "--json" in sys.argv

    if not target.is_absolute():
        target = REPO_ROOT / target

    if not target.exists():
        print(f"[ERROR] Path not found: {target}", file=sys.stderr)
        sys.exit(1)

    # Resolve target → single skill or directory of skills
    if (target / "manifest.yaml").exists():
        skill_dirs = [target]
    else:
        # Only include subdirs that are actual skills (have manifest.yaml).
        # Avoids confusing errors for shared/utility directories placed under skills/.
        skill_dirs = sorted(
            d for d in target.iterdir()
            if d.is_dir()
            and not d.name.startswith(".")
            and (d / "manifest.yaml").exists()
        )

    total_errors   = 0
    total_warnings = 0

    if use_json:
        # ── JSON output ───────────────────────────────────────────────────────
        all_results: dict = {}
        for skill_dir in skill_dirs:
            r = validate_skill(skill_dir)
            all_results[skill_dir.name] = r
            total_errors   += len(r["errors"])
            total_warnings += len(r["warnings"])

        print(json.dumps({
            "summary": {
                "skills_validated": len(skill_dirs),
                "total_errors":     total_errors,
                "total_warnings":   total_warnings,
                "all_valid":        total_errors == 0,
            },
            "skills": all_results,
        }, indent=2))

    else:
        # ── Human output ──────────────────────────────────────────────────────
        for skill_dir in skill_dirs:
            r = validate_skill(skill_dir)
            total_errors   += len(r["errors"])
            total_warnings += len(r["warnings"])
            _print_human(r, skill_dir.name)

        sep = "=" * 55
        print(f"\n{sep}")
        print(f"  Skills validated : {len(skill_dirs)}")
        print(f"  Total errors     : {total_errors}")
        print(f"  Total warnings   : {total_warnings}")

        if total_errors == 0:
            print("\n[OK] All skills valid  (warnings are non-blocking)")
        else:
            print(f"\n[FAIL] {total_errors} error(s) must be fixed before merge")

    sys.exit(0 if total_errors == 0 else 1)


if __name__ == "__main__":
    main()
