#!/usr/bin/env python3
"""Smoke test for human-writing skill."""

import json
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


def _read(rel: str) -> str:
    path = SKILL_DIR / rel
    return path.read_text(encoding="utf-8") if path.exists() else ""


def _yaml_value(text: str, key: str) -> str:
    for line in text.splitlines():
        line = line.strip()
        if line.startswith(key + ":"):
            return line[len(key) + 1 :].strip().strip('"').strip("'")
    return ""


def test_required_files() -> None:
    required = [
        "SKILL.md",
        "manifest.yaml",
        "README.md",
        "CHANGELOG.md",
        "agents/claude.md",
        "agents/google-antigravity.md",
        "agents/cline.md",
        "agents/continue.md",
        "agents/codex.md",
        "rules/safety.md",
        "rules/boundaries.md",
        "rules/naming.md",
        "rules/data-handling.md",
        "workflows/01-assess-text.md",
        "workflows/02-normalize-symbols.md",
        "workflows/03-verify-language-preservation.md",
        "workflows/04-final-check.md",
        "references/output-schema.md",
        "references/normalization-map.md",
        "references/language-preservation.md",
        "references/troubleshooting.md",
        "examples/example-01.md",
        "evals/evals.json",
        "templates/normalized-response.md",
        "scripts/README.md",
    ]
    missing = [rel for rel in required if not (SKILL_DIR / rel).exists()]
    if missing:
        fail("Missing required files: " + ", ".join(missing))
    else:
        ok("All expected files are present")


def test_manifest_core_fields() -> None:
    manifest = _read("manifest.yaml")
    checks = [
        "name: human-writing",
        "version: 0.1.0",
        "license: MIT",
        "activation: /human-writing",
        "status: draft",
        "trigger_keywords:",
        "trigger_contexts:",
        "agent_compatibility:",
        "asset_layers:",
    ]
    missing = [entry for entry in checks if entry not in manifest]
    if missing:
        fail("manifest.yaml missing expected content: " + ", ".join(missing))
    else:
        ok("manifest.yaml contains core packaging fields")


def test_skillmd_contract() -> None:
    skillmd = _read("SKILL.md")
    required = [
        "# /human-writing",
        "## Trigger",
        "# Objective",
        "# Read Order",
        "# Operating Rules",
        "# Deliverables",
        "Vietnamese accents",
    ]
    missing = [entry for entry in required if entry not in skillmd]
    if missing:
        fail("SKILL.md missing contract sections/content: " + ", ".join(missing))
    else:
        ok("SKILL.md contains required AI-OS contract sections")


def test_preservation_rule_present() -> None:
    safety = _read("rules/safety.md")
    language_ref = _read("references/language-preservation.md")
    if "Do not strip accents" in safety and "Incorrect" in language_ref:
        ok("Language preservation guidance is present")
    else:
        fail("Missing explicit language preservation guidance")


def test_evals_have_negative_case() -> None:
    evals_path = SKILL_DIR / "evals" / "evals.json"
    data = json.loads(evals_path.read_text(encoding="utf-8"))
    cases = data.get("evals", [])
    has_negative = any(not item.get("should_trigger", True) for item in cases)
    if has_negative:
        ok("evals/evals.json contains a near-miss negative case")
    else:
        fail("evals/evals.json must contain a should_trigger=false case")


def test_output_contract_mentions_normalized_text() -> None:
    output_schema = _read("references/output-schema.md")
    if "normalized_text" in output_schema and "Preservation Warnings" in output_schema:
        ok("Output schema defines normalized text and warnings")
    else:
        fail("Output schema is missing normalized_text or Preservation Warnings")


if __name__ == "__main__":
    tests = [
        test_required_files,
        test_manifest_core_fields,
        test_skillmd_contract,
        test_preservation_rule_present,
        test_evals_have_negative_case,
        test_output_contract_mentions_normalized_text,
    ]

    for test in tests:
        try:
            test()
        except Exception as exc:
            fail(f"Exception in {test.__name__}: {exc}")

    total = PASS + FAIL
    print(f"\nResult: {PASS}/{total} passed")
    sys.exit(1 if FAIL else 0)
