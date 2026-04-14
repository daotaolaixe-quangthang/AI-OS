#!/usr/bin/env python3
"""Smoke test for mitmproxy-traffic-capture skill (Schema v2.0.0).

Zero external dependencies -- pure Python stdlib only.
"""

import sys
from pathlib import Path

SKILL_DIR = Path(__file__).parent.parent
PASS_COUNT = 0
FAIL_COUNT = 0


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def ok(msg: str) -> None:
    global PASS_COUNT
    print(f"[PASS] {msg}")
    PASS_COUNT += 1


def fail(msg: str) -> None:
    global FAIL_COUNT
    print(f"[FAIL] {msg}")
    FAIL_COUNT += 1


def _read(rel: str) -> str:
    p = SKILL_DIR / rel
    return p.read_text(encoding="utf-8") if p.exists() else ""


def _yaml_value(text: str, key: str) -> str:
    """Extract first 'key: value' from YAML text (minimal, no PyYAML)."""
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith(key + ":"):
            return stripped[len(key) + 1:].strip().strip('"').strip("'")
    return ""


# ---------------------------------------------------------------------------
# Tests -- Structure
# ---------------------------------------------------------------------------

def test_required_files() -> None:
    required = [
        "SKILL.md",
        "manifest.yaml",
        "README.md",
        "CHANGELOG.md",
        "references/output-schema.md",
        "rules/safety.md",
        "workflows/01-environment-setup.md",
        "workflows/02-start-capture.md",
        "workflows/05-cleanup.md",
    ]
    missing = [f for f in required if not (SKILL_DIR / f).exists()]
    if missing:
        fail(f"Missing required files: {', '.join(missing)}")
    else:
        ok(f"All {len(required)} required files present")


def test_agent_adapters() -> None:
    agents = ["claude", "google-antigravity", "cline", "continue", "codex"]
    missing = [a for a in agents if not (SKILL_DIR / "agents" / f"{a}.md").exists()]
    if missing:
        fail(f"Missing agent adapters: {', '.join(missing)}")
    else:
        ok(f"All {len(agents)} agent adapters present")


def test_scripts() -> None:
    required = ["capture_addon.py", "analyze.py", "fake_addon.py", "cdp_capture.py"]
    missing = [s for s in required if not (SKILL_DIR / "scripts" / s).exists()]
    if missing:
        fail(f"Missing scripts: {', '.join(missing)}")
    else:
        ok(f"Core scripts present ({len(required)} files)")


# ---------------------------------------------------------------------------
# Tests -- manifest.yaml v2.0 fields (zero-dep string parsing)
# ---------------------------------------------------------------------------

def test_manifest_name() -> None:
    manifest = _read("manifest.yaml")
    val = _yaml_value(manifest, "name")
    if val == "mitmproxy-traffic-capture":
        ok(f"manifest.yaml name = {val}")
    else:
        fail(f"manifest.yaml name mismatch (got: '{val}')")


def test_manifest_status() -> None:
    manifest = _read("manifest.yaml")
    val = _yaml_value(manifest, "status")
    if val == "stable":
        ok(f"manifest.yaml status = {val}")
    else:
        fail(f"manifest.yaml status should be 'stable' (got: '{val}')")


def test_manifest_agent_compatibility() -> None:
    manifest = _read("manifest.yaml")
    if "claude" in manifest and "google-antigravity" in manifest:
        ok("manifest.yaml agent_compatibility includes claude & google-antigravity")
    else:
        fail("manifest.yaml agent_compatibility missing claude or google-antigravity")


def test_manifest_license() -> None:
    """v2.0 -- license field required."""
    manifest = _read("manifest.yaml")
    val = _yaml_value(manifest, "license")
    if val:
        ok(f"manifest.yaml license = {val}")
    else:
        fail("manifest.yaml missing 'license' field (required in v2.0)")


def test_manifest_activation() -> None:
    """v2.0 -- activation field must be /skill-name format."""
    manifest = _read("manifest.yaml")
    val = _yaml_value(manifest, "activation")
    if val == "/mitmproxy-traffic-capture":
        ok(f"manifest.yaml activation = {val}")
    elif val.startswith("/"):
        fail(f"manifest.yaml activation wrong value (got: '{val}', expected: '/mitmproxy-traffic-capture')")
    else:
        fail("manifest.yaml missing or invalid 'activation' field (required in v2.0)")


def test_manifest_metadata_created() -> None:
    """v2.0 -- metadata.created field."""
    manifest = _read("manifest.yaml")
    val = _yaml_value(manifest, "created")
    import re
    if val and re.match(r"^\d{4}-\d{2}-\d{2}$", val):
        ok(f"manifest.yaml metadata.created = {val}")
    else:
        fail(f"manifest.yaml missing or invalid 'metadata.created' (got: '{val}')")


def test_manifest_metadata_author() -> None:
    """v2.0 -- metadata.author field."""
    manifest = _read("manifest.yaml")
    val = _yaml_value(manifest, "author")
    if val:
        ok(f"manifest.yaml metadata.author = {val}")
    else:
        fail("manifest.yaml missing 'metadata.author' field")


# ---------------------------------------------------------------------------
# Tests -- SKILL.md v2.1 frontmatter
# ---------------------------------------------------------------------------

def test_skillmd_frontmatter() -> None:
    """v2.1 -- SKILL.md must start with YAML frontmatter."""
    skillmd = _read("SKILL.md")
    if skillmd.startswith("---"):
        ok("SKILL.md starts with YAML frontmatter '---'")
    else:
        fail("SKILL.md does not start with YAML frontmatter '---' (required in v2.1)")


def test_skillmd_slash_header() -> None:
    """v2.1 -- First H1 must be /skill-name format."""
    skillmd = _read("SKILL.md")
    header = "# /mitmproxy-traffic-capture"
    if header in skillmd:
        ok(f"SKILL.md has slash header '{header}'")
    else:
        fail(f"SKILL.md missing slash header '{header}' (required in v2.1)")


def test_skillmd_trigger_section() -> None:
    """v2.1 -- Must have Trigger section for invocation examples."""
    skillmd = _read("SKILL.md")
    if "## Trigger" in skillmd:
        ok("SKILL.md has '## Trigger' section")
    else:
        fail("SKILL.md missing '## Trigger' section (required in v2.1)")


# ---------------------------------------------------------------------------
# Runner
# ---------------------------------------------------------------------------

TESTS = [
    # Structure
    test_required_files,
    test_agent_adapters,
    test_scripts,
    # manifest v2.0
    test_manifest_name,
    test_manifest_status,
    test_manifest_agent_compatibility,
    test_manifest_license,
    test_manifest_activation,
    test_manifest_metadata_created,
    test_manifest_metadata_author,
    # SKILL.md v2.1
    test_skillmd_frontmatter,
    test_skillmd_slash_header,
    test_skillmd_trigger_section,
]

if __name__ == "__main__":
    print(f"[SMOKE] mitmproxy-traffic-capture | {len(TESTS)} tests\n")

    for t in TESTS:
        try:
            t()
        except Exception as e:
            fail(f"Exception in {t.__name__}: {e}")

    total = PASS_COUNT + FAIL_COUNT
    print(f"\nResult: {PASS_COUNT}/{total} passed")

    if FAIL_COUNT:
        print(f"FAILED: {FAIL_COUNT} test(s) failed")
        sys.exit(1)
    else:
        print("PASSED: All smoke tests for mitmproxy-traffic-capture")
