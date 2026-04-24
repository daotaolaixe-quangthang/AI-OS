#!/usr/bin/env python3
"""Smoke test for video-multimodal-package skill (Schema v2.0.0)."""

import sys
from pathlib import Path

SKILL_DIR = Path(__file__).parent.parent
PASS = 0
FAIL = 0


def ok(msg: str) -> None:
    global PASS
    print(f"[PASS] {msg}")
    PASS += 1


def fail(msg: str) -> None:
    global FAIL
    print(f"[FAIL] {msg}")
    FAIL += 1


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _read(rel: str) -> str:
    p = SKILL_DIR / rel
    return p.read_text(encoding="utf-8") if p.exists() else ""


def _yaml_value(text: str, key: str) -> str:
    """Minimal key: value extractor from YAML text."""
    for line in text.splitlines():
        line = line.strip()
        if line.startswith(key + ":"):
            val = line[len(key) + 1:].strip().strip('"').strip("'")
            return val
    return ""


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

def test_required_files() -> None:
    required = [
        "SKILL.md", "manifest.yaml", "README.md", "CHANGELOG.md",
        "install.sh",
        "references/output-schema.md",
        "rules/safety.md",
        "workflows/01-environment-setup.md",
        "evals/evals.json",
    ]
    missing = [f for f in required if not (SKILL_DIR / f).exists()]
    if missing:
        fail(f"Missing required files: {', '.join(missing)}")
    else:
        ok("All required files present")


def test_agent_adapters() -> None:
    agents = ["claude", "google-antigravity", "cline", "continue", "codex"]
    missing = [a for a in agents if not (SKILL_DIR / "agents" / f"{a}.md").exists()]
    if missing:
        fail(f"Missing agent adapters: {', '.join(missing)}")
    else:
        ok("All agent adapters present")


def test_manifest_license() -> None:
    manifest = _read("manifest.yaml")
    if "license:" in manifest:
        ok("manifest.yaml has 'license' field")
    else:
        fail("manifest.yaml missing 'license' field")


def test_manifest_activation() -> None:
    manifest = _read("manifest.yaml")
    val = _yaml_value(manifest, "activation")
    if val.startswith("/"):
        ok(f"manifest.yaml activation = {val}")
    else:
        fail(f"manifest.yaml 'activation' missing or invalid (got: '{val}')")


def test_manifest_metadata() -> None:
    manifest = _read("manifest.yaml")
    checks = ["created:", "last_reviewed:", "review_interval_days:", "author:"]
    missing = [c for c in checks if c not in manifest]
    if missing:
        fail(f"manifest.yaml metadata missing: {', '.join(missing)}")
    else:
        ok("manifest.yaml metadata block complete")


def test_skillmd_frontmatter() -> None:
    skillmd = _read("SKILL.md")
    if skillmd.startswith("---"):
        ok("SKILL.md starts with YAML frontmatter")
    else:
        fail("SKILL.md does not start with YAML frontmatter '---'")


def test_skillmd_slash_header() -> None:
    skillmd = _read("SKILL.md")
    skill_name = SKILL_DIR.name
    header = f"# /{skill_name}"
    if header in skillmd:
        ok(f"SKILL.md has slash header '{header}'")
    else:
        fail(f"SKILL.md missing slash header '{header}'")


def test_skillmd_trigger_section() -> None:
    skillmd = _read("SKILL.md")
    if "## Trigger" in skillmd:
        ok("SKILL.md has '## Trigger' section")
    else:
        fail("SKILL.md missing '## Trigger' section")


# ---------------------------------------------------------------------------
# Runner
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    tests = [
        test_required_files,
        test_agent_adapters,
        test_manifest_license,
        test_manifest_activation,
        test_manifest_metadata,
        test_skillmd_frontmatter,
        test_skillmd_slash_header,
        test_skillmd_trigger_section,
    ]
    for t in tests:
        try:
            t()
        except Exception as e:
            fail(f"Exception in {t.__name__}: {e}")

    total = PASS + FAIL
    print(f"\nResult: {PASS}/{total} passed")
    if FAIL:
        sys.exit(1)
