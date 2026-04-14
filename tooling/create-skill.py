#!/usr/bin/env python3
"""
create-skill.py v2.0 -- Scaffold a new AI-OS skill module (Schema v2.0.0)
Usage:
  python tooling/create-skill.py --name my-new-skill
  python tooling/create-skill.py --name my-new-skill --description "Brief description"
  python tooling/create-skill.py --name my-new-skill --no-validate
"""

import os
import re
import sys
import json
import argparse
import subprocess
from pathlib import Path
from datetime import date

# ---------------------------------------------------------------------------
REPO_ROOT  = Path(__file__).parent.parent
SKILLS_DIR = REPO_ROOT / "skills"
TOOLING    = REPO_ROOT / "tooling"

REQUIRED_DIRS = [
    "agents", "rules", "workflows", "references",
    "scripts", "templates", "tests", "examples", "evals", "assets",
]

AGENT_NAMES = ["claude", "google-antigravity", "cline", "continue", "codex"]

# Name validation -- must match validate-skill.py NAME_RE exactly
_NAME_RE          = re.compile(r"^[a-z0-9]([a-z0-9-]*[a-z0-9])?$")
_CONSEC_HYPHEN_RE = re.compile(r"--")


def validate_name(name: str) -> bool:
    """
    Validate a skill name using the same rules as validate-skill.py:
      - Pattern: ^[a-z0-9]([a-z0-9-]*[a-z0-9])?$
      - No consecutive hyphens
      - Minimum 3 characters (avoids trivially short names like 'ab')
      - Maximum 64 characters
    """
    if len(name) < 3 or len(name) > 64:
        return False
    if not _NAME_RE.match(name):
        return False
    if _CONSEC_HYPHEN_RE.search(name):
        return False
    return True


def _print(msg: str) -> None:
    """Safe print -- ASCII only, no emoji (Windows cp1252 safe)."""
    safe = msg.encode("ascii", errors="replace").decode("ascii")
    print(safe)


def create_skill(name: str, description: str = "", run_checks: bool = True) -> Path:
    skill_dir = SKILLS_DIR / name
    if skill_dir.exists():
        _print(f"[ERROR] Skill '{name}' already exists at: {skill_dir}")
        sys.exit(1)

    _print(f"\n[CREATE] Scaffolding skill: {name}")
    _print(f"   Path: {skill_dir}\n")

    # -- Create all directories -------------------------------------------
    for d in REQUIRED_DIRS:
        (skill_dir / d).mkdir(parents=True, exist_ok=True)
        _print(f"   [+] dir: {d}/")

    today = date.today().isoformat()
    desc  = description or (
        f"Use this skill when working with {name.replace('-', ' ')}. "
        f"Invoke with /{name} to activate when you need to perform "
        f"{name.replace('-', ' ')} tasks. Provides step-by-step execution "
        "workflows, references, and agent-specific adapters."
    )

    # -------------------------------------------------------------------
    # manifest.yaml  (Schema v2.0.0 -- 16 required fields + changelog)
    # -------------------------------------------------------------------
    name_human = name.replace('-', ' ')
    manifest_content = f"""\
name: {name}
version: 1.0.0
license: MIT
activation: /{name}
description: >
  Use this skill when working with {name_human}.
  Invoke with /{name} when you need to {name_human}: TODO describe
  concrete scenarios, user phrases, or problems that should trigger
  this skill. Add WHEN triggers so agents invoke accurately.

trigger_keywords:
  - {name_human}
  - add-keyword-2-here
  - add-keyword-3-here

trigger_contexts:
  - TODO describe a concrete scenario when this skill applies
  - TODO describe another concrete scenario or user need

entrypoint: SKILL.md
readme: README.md
changelog: CHANGELOG.md

tags:
  - {name.split('-')[0]}

platforms:
  - windows
  - linux

agent_compatibility:
  - claude
  - google-antigravity
  - cline
  - continue
  - codex

recommended_files:
  - SKILL.md
  - workflows/01-environment-setup.md
  - references/output-schema.md

inputs:
  - name: TODO
    description: Describe required input

outputs:
  - name: TODO
    description: Describe expected output

dependencies:
  external: []
  required_tools: []

entry_workflows:
  - workflows/01-environment-setup.md

status: draft

metadata:
  author: AI-OS Contributors
  created: {today}
  last_reviewed: {today}
  review_interval_days: 90
"""
    (skill_dir / "manifest.yaml").write_text(manifest_content, encoding="utf-8")
    _print("   [+] manifest.yaml")

    # -------------------------------------------------------------------
    # SKILL.md  (v2.1 standard -- frontmatter + slash header + Trigger)
    # -------------------------------------------------------------------
    skill_md_content = f"""\
---
name: {name}
version: 1.0.0
license: MIT
activation: /{name}
description: >
  {desc}
metadata:
  author: AI-OS Contributors
  created: {today}
  last_reviewed: {today}
  review_interval_days: 90
---

# /{name} -- TODO: Short Description

TODO: One or two sentences describing what this skill does and when to use it.

---

## Trigger

Invoke this skill with any of the following:

- `/{name}`
- "help me with {name.replace('-', ' ')}"
- "run {name.replace('-', ' ')}"
- "TODO: add 1+ more natural-language user phrases here"

**Does NOT apply when:**

- TODO: near-miss scenario 1 (similar task but different tool/skill)
- TODO: near-miss scenario 2 (same domain but this skill is overkill)

---

# Objective

TODO: Describe what this skill helps the agent accomplish.

---

# Read Order

**Step 0 -- Agent self-identify**
Check if `agents/<your-agent-name>.md` exists. If yes, read it first.

**Step 1 -- Environment**
Read `workflows/01-environment-setup.md` to verify prerequisites.

**Step 2 -- TODO**
Add your main workflows here.

**Reference on demand**
- `references/output-schema.md` -- required output format

---

# Operating Rules

1. TODO: Add operating rules here.

---

# Deliverables

- TODO: List expected output files or artifacts.

---

# Reference Files

| File | Purpose | Load When |
|------|---------|-----------|
| `workflows/01-environment-setup.md` | Environment prerequisites | Always |
| `references/output-schema.md` | Output format specification | Before writing output |
"""
    (skill_dir / "SKILL.md").write_text(skill_md_content, encoding="utf-8")
    _print("   [+] SKILL.md")

    # -------------------------------------------------------------------
    # README.md
    # -------------------------------------------------------------------
    readme_content = f"""\
# {name}

{desc}

---

## Activate This Skill

Use the slash invocation:

```
/{name}
```

Or point your AI agent directly to this folder:

```
AI-OS/skills/{name}
```

---

## Quick Import Guide

```
1. manifest.yaml   <- machine-readable metadata
2. SKILL.md        <- AI entrypoint (start here)
3. agents/         <- adapter for your specific agent
4. workflows/      <- step-by-step execution
5. references/     <- technical depth on demand
```

---

## Version

See [manifest.yaml](manifest.yaml).
"""
    (skill_dir / "README.md").write_text(readme_content, encoding="utf-8")
    _print("   [+] README.md")

    # -------------------------------------------------------------------
    # CHANGELOG.md
    # -------------------------------------------------------------------
    changelog_content = f"""\
# CHANGELOG -- {name}

## [1.0.0] - {today}

- Initial scaffold generated by `tooling/create-skill.py` v2.0
"""
    (skill_dir / "CHANGELOG.md").write_text(changelog_content, encoding="utf-8")
    _print("   [+] CHANGELOG.md")

    # -------------------------------------------------------------------
    # agents/*.md -- one adapter per supported agent
    # -------------------------------------------------------------------
    for agent in AGENT_NAMES:
        adapter_content = f"""\
# {agent.title()} Adapter -- {name}

## Load Order

```
1. manifest.yaml
2. SKILL.md
3. agents/{agent}.md  <- this file
4. workflows/<relevant>.md
```

## Activation

Invoke with: `/{name}`

## Task Routing

| User Task | Workflow |
|-----------|----------|
| Setup | `workflows/01-environment-setup.md` |

## Output Discipline

Follow `references/output-schema.md` for all outputs.
"""
        (skill_dir / "agents" / f"{agent}.md").write_text(adapter_content, encoding="utf-8")
    _print(f"   [+] agents/ ({len(AGENT_NAMES)} adapters)")

    # -------------------------------------------------------------------
    # rules/safety.md
    # -------------------------------------------------------------------
    safety_content = f"""\
# Safety Rules -- {name}

## RULE S-01 -- TODO

Add safety rules specific to this skill.
"""
    (skill_dir / "rules" / "safety.md").write_text(safety_content, encoding="utf-8")
    _print("   [+] rules/safety.md")

    # -------------------------------------------------------------------
    # workflows/01-environment-setup.md
    # -------------------------------------------------------------------
    workflow_content = f"""\
# Workflow 01 -- Environment Setup
# {name}

> Run this once per machine.

## Step 1 -- Verify Prerequisites

TODO: Add prerequisite checks.

## Checklist

- [ ] TODO: Add checklist items.
"""
    (skill_dir / "workflows" / "01-environment-setup.md").write_text(workflow_content, encoding="utf-8")
    _print("   [+] workflows/01-environment-setup.md")

    # -------------------------------------------------------------------
    # references/output-schema.md
    # -------------------------------------------------------------------
    output_schema_content = f"""\
# Output Schema -- {name}

All outputs from this skill must conform to this schema.

## Primary Output

Describe the expected output format here.

```json
{{
  "TODO": "define your output structure"
}}
```
"""
    (skill_dir / "references" / "output-schema.md").write_text(output_schema_content, encoding="utf-8")
    _print("   [+] references/output-schema.md")

    # -------------------------------------------------------------------
    # tests/smoke.py -- v2 with license/activation/metadata/slash checks
    # -------------------------------------------------------------------
    smoke_content = f"""\
#!/usr/bin/env python3
\"\"\"Smoke test for {name} skill (Schema v2.0.0).\"\"\"

import sys
from pathlib import Path

SKILL_DIR = Path(__file__).parent.parent
PASS = 0
FAIL = 0


def ok(msg: str) -> None:
    global PASS
    print(f"[PASS] {{msg}}")
    PASS += 1


def fail(msg: str) -> None:
    global FAIL
    print(f"[FAIL] {{msg}}")
    FAIL += 1


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _read(rel: str) -> str:
    p = SKILL_DIR / rel
    return p.read_text(encoding="utf-8") if p.exists() else ""


def _yaml_value(text: str, key: str) -> str:
    \"\"\"Minimal key: value extractor from YAML text.\"\"\"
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
        "references/output-schema.md",
        "rules/safety.md",
        "workflows/01-environment-setup.md",
        "evals/evals.json",
    ]
    missing = [f for f in required if not (SKILL_DIR / f).exists()]
    if missing:
        fail(f"Missing required files: {{', '.join(missing)}}")
    else:
        ok("All required files present")


def test_agent_adapters() -> None:
    agents = ["claude", "google-antigravity", "cline", "continue", "codex"]
    missing = [a for a in agents if not (SKILL_DIR / "agents" / f"{{a}}.md").exists()]
    if missing:
        fail(f"Missing agent adapters: {{', '.join(missing)}}")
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
        ok(f"manifest.yaml activation = {{val}}")
    else:
        fail(f"manifest.yaml 'activation' missing or invalid (got: '{{val}}')")


def test_manifest_metadata() -> None:
    manifest = _read("manifest.yaml")
    checks = ["created:", "last_reviewed:", "review_interval_days:", "author:"]
    missing = [c for c in checks if c not in manifest]
    if missing:
        fail(f"manifest.yaml metadata missing: {{', '.join(missing)}}")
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
    header = f"# /{{skill_name}}"
    if header in skillmd:
        ok(f"SKILL.md has slash header '{{header}}'")
    else:
        fail(f"SKILL.md missing slash header '{{header}}'")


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
            fail(f"Exception in {{t.__name__}}: {{e}}")

    total = PASS + FAIL
    print(f"\\nResult: {{PASS}}/{{total}} passed")
    if FAIL:
        sys.exit(1)
"""
    (skill_dir / "tests" / "smoke.py").write_text(smoke_content, encoding="utf-8")
    _print("   [+] tests/smoke.py")

    # -------------------------------------------------------------------
    # examples/example-01.md  (required by validator -- at least 1 file)
    # -------------------------------------------------------------------
    example_content = f"""\
# Example 01 -- {name}

## Use Case

TODO: Describe the example use case.

## Invocation

```
/{name}
```

## Expected Output

TODO: Describe what the agent should produce.
"""
    (skill_dir / "examples" / "example-01.md").write_text(example_content, encoding="utf-8")
    _print("   [+] examples/example-01.md")

    # -------------------------------------------------------------------
    # evals/evals.json -- invocation quality test cases
    # -------------------------------------------------------------------
    evals_content = json.dumps({
        "skill_name": name,
        "version": "1.0.0",
        "evals": [
            {
                "id": 1,
                "name": "basic-invocation",
                "prompt": f"TODO: Write a realistic user prompt that should trigger /{name}",
                "expected_output": "TODO: Describe what a good response looks like",
                "should_trigger": True,
                "tags": ["basic", "should-trigger"]
            },
            {
                "id": 2,
                "name": "near-miss-negative",
                "prompt": f"TODO: Write a similar-sounding prompt that should NOT trigger /{name}",
                "expected_output": "TODO: Describe expected non-invocation behavior",
                "should_trigger": False,
                "tags": ["negative", "near-miss"]
            },
            {
                "id": 3,
                "name": "edge-case",
                "prompt": f"TODO: Write a prompt testing an edge/unusual case for /{name}",
                "expected_output": "TODO: Describe what edge-case handling looks like",
                "should_trigger": True,
                "tags": ["edge-case", "should-trigger"]
            }
        ]
    }, indent=2, ensure_ascii=False)
    (skill_dir / "evals" / "evals.json").write_text(evals_content + "\n", encoding="utf-8")
    _print("   [+] evals/evals.json")

    # -------------------------------------------------------------------
    # .gitkeep for truly empty folders
    # -------------------------------------------------------------------
    for d in ["templates", "assets", "scripts"]:
        (skill_dir / d / ".gitkeep").touch()
    _print("   [+] .gitkeep in templates/ assets/ scripts/")

    # -------------------------------------------------------------------
    # install.sh -- generate from tooling/install-template.sh
    # -------------------------------------------------------------------
    install_template = TOOLING / "install-template.sh"
    if install_template.exists():
        template_text = install_template.read_text(encoding="utf-8")
        install_text  = template_text.replace("{{SKILL_NAME}}", name)
        install_sh    = skill_dir / "install.sh"
        install_sh.write_text(install_text, encoding="utf-8")
        # chmod +x on Unix; skip silently on Windows
        try:
            install_sh.chmod(install_sh.stat().st_mode | 0o755)
        except Exception:
            pass
        _print("   [+] install.sh (generated from template)")
    else:
        _print("   [SKIP] install.sh -- install-template.sh not found in tooling/")

    _print(f"\n[OK] Skill '{name}' scaffolded at: {skill_dir}")

    # -------------------------------------------------------------------
    # Post-create: auto-run validate-skill.py + security-scan.py
    # -------------------------------------------------------------------
    if run_checks:
        _print("\n[CHECK] Running quality gates...\n")
        _run_post_checks(name, skill_dir)

    _print("\nNext steps:")
    _print(f"   1. Edit SKILL.md       -- replace TODO sections")
    _print(f"   2. Edit manifest.yaml  -- fill inputs/outputs/dependencies")
    _print(f"   3. Add workflows in    workflows/")
    _print(f"   4. Run: python tooling/validate-skill.py skills/{name}")

    return skill_dir


# ---------------------------------------------------------------------------

def _run_post_checks(name: str, skill_dir: Path) -> None:
    """Run validate-skill.py + security-scan.py; print results."""
    validate_script  = TOOLING / "validate-skill.py"
    security_script  = TOOLING / "security-scan.py"

    checks = [
        ("validate-skill.py", validate_script, str(skill_dir)),
        ("security-scan.py",  security_script, str(skill_dir)),
    ]

    all_ok = True
    for label, script, target in checks:
        if not script.exists():
            _print(f"   [SKIP] {label} -- script not found at {script}")
            continue

        _print(f"--- {label} ---")
        try:
            result = subprocess.run(
                [sys.executable, str(script), target],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            # Print output (sanitise non-ASCII for Windows safety)
            out = result.stdout.encode("ascii", errors="replace").decode("ascii")
            err = result.stderr.encode("ascii", errors="replace").decode("ascii")
            if out.strip():
                print(out)
            if err.strip():
                print(err)

            if result.returncode == 0:
                _print(f"[PASS] {label}")
            else:
                _print(f"[FAIL] {label} exited with code {result.returncode}")
                all_ok = False
        except Exception as exc:
            _print(f"[ERROR] Could not run {label}: {exc}")
            all_ok = False

    if all_ok:
        _print("\n[OK] All quality gates passed. Skill is ready.")
    else:
        _print("\n[WARN] Some quality gates failed. Fix issues before committing.")


# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Scaffold a new AI-OS skill module (Schema v2.0.0)"
    )
    parser.add_argument("--name",        required=True, help="Skill name (kebab-case)")
    parser.add_argument("--description", default="",   help="Brief description (optional)")
    parser.add_argument(
        "--no-validate",
        action="store_true",
        help="Skip post-create validate-skill.py + security-scan.py"
    )
    args = parser.parse_args()

    if not validate_name(args.name):
        _print(f"[ERROR] Invalid skill name: '{args.name}'")
        _print("   Rules: lowercase letters/digits/hyphens, no consecutive hyphens")
        _print("   Length: 3-64 characters")
        _print("   Regex:  ^[a-z0-9]([a-z0-9-]*[a-z0-9])?$")
        _print("   Example: my-new-skill, data-analysis, web3-audit")
        sys.exit(1)

    create_skill(args.name, args.description, run_checks=not args.no_validate)


if __name__ == "__main__":
    main()
