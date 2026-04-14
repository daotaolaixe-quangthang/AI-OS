# Authoring Guide — Creating a New AI-OS Skill

This guide explains how to create, structure, validate, and publish a new skill in the AI-OS monorepo.

---

## Quick Start

```bash
# Scaffold a new skill (auto-generates Schema v2.0.0 compliant structure)
python tooling/create-skill.py --name my-new-skill

# With a custom description
python tooling/create-skill.py --name my-new-skill --description "Use this skill when..."

# Skip automatic quality gate checks
python tooling/create-skill.py --name my-new-skill --no-validate
```

This one command generates the full folder structure, all required files, agent adapters, and runs `validate-skill.py` + `security-scan.py` automatically.

---

## Naming Your Skill

| Rule | Example |
|------|---------|
| `kebab-case` only | `my-new-skill` ✅ |
| Lowercase letters, digits, hyphens | `web3-audit` ✅ |
| No consecutive hyphens | `my--skill` ❌ |
| Length: 3–64 characters | `ab` ❌ |
| Must match folder name exactly | `name: my-new-skill` in `manifest.yaml` ✅ |

---

## Folder Structure Created

```
skills/my-new-skill/
├── SKILL.md                        ← AI entrypoint (edit TODO sections)
├── manifest.yaml                   ← Machine metadata (fill inputs/outputs/dependencies)
├── README.md                       ← Human-facing quick start
├── CHANGELOG.md                    ← Version history
├── install.sh                      ← Cross-platform installer (14 platforms)
├── agents/
│   ├── claude.md                   ← Claude adapter (REQUIRED)
│   ├── google-antigravity.md       ← Antigravity adapter (REQUIRED)
│   ├── cline.md
│   ├── continue.md
│   └── codex.md
├── rules/
│   └── safety.md                   ← Operational safety rules (REQUIRED)
├── workflows/
│   └── 01-environment-setup.md     ← At least one workflow (REQUIRED)
├── references/
│   └── output-schema.md            ← Output contract (REQUIRED)
├── scripts/                        ← Deterministic execution scripts
├── templates/                      ← Output templates
├── tests/
│   └── smoke.py                    ← Zero-dependency smoke test
├── examples/
│   └── example-01.md
├── evals/
│   └── evals.json                  ← Invocation quality test cases
└── assets/
```

---

## What to Edit After Scaffolding

### 0. `install.sh` — No Edit Needed (Scoped Install Supported)

The generated `install.sh` already supports the full flag set from the template:

```bash
# Standard usage
sh install.sh                     # auto-detect
sh install.sh --list              # see all platforms
sh install.sh --all               # install everywhere
sh install.sh --dry-run           # preview only
sh install.sh --uninstall         # remove

# Scoped install (built into every generated skill)
sh install.sh --ai-tool antigravity                           # one AI tool
sh install.sh --project /path/to/project                     # specific project
sh install.sh --project --ai-tool cline                      # current dir + one tool
sh install.sh --project /path/to/project --ai-tool cline     # both combined
```

> `--project` affects only **project-type** platforms (`cursor_project`, `cline`, `copilot`, `kiro`, `trae`, `roo`).  
> `--ai-tool` restricts to any single platform by name. See `docs/import-guide.md` for the full name table.

### 1. `SKILL.md` — Most Important
Replace all `TODO` sections:
- **Trigger section:** Add 3+ natural-language phrases users might say
- **Objective:** What the skill helps the agent accomplish
- **Read Order:** Customize the workflow loading instructions
- **Operating Rules:** Add skill-specific safety and behavior rules
- **Deliverables:** List expected output files/artifacts

### 2. `manifest.yaml`
Fill in these sections:
```yaml
description: >
  Use this skill when [concrete scenario]. Invoke with /my-skill
  when [user need 1] or [user need 2].
  Activates on: [keyword 1], [keyword 2], [keyword 3].

trigger_keywords:
  - keyword users might say
  - another phrase
  - at least 3 entries

trigger_contexts:
  - Concrete scenario when skill applies
  - Another concrete use case

inputs:
  - What the skill expects from the user

outputs:
  - What the skill produces

dependencies:
  external:
    - url: https://docs.example.com
      name: Example Docs
      type: docs
  required_tools:
    - python >= 3.9
```

### 3. `evals/evals.json`
Add realistic test cases:
```json
{
  "skill_name": "my-new-skill",
  "version": "1.0.0",
  "evals": [
    {
      "id": 1,
      "name": "basic-trigger",
      "prompt": "A realistic user prompt that SHOULD trigger this skill",
      "expected_output": "What a good agent response looks like",
      "should_trigger": true
    },
    {
      "id": 2,
      "name": "near-miss-negative",
      "prompt": "A similar prompt that should NOT trigger this skill",
      "expected_output": "Agent uses a different tool/skill instead",
      "should_trigger": false
    }
  ]
}
```
> At least 1 `should_trigger: false` case is required to prevent over-invocation.

---

## Quality Gates (must pass before merge)

```bash
# Gate 1: Structure + manifest compliance (0 errors required)
python tooling/validate-skill.py skills/my-new-skill

# Gate 2: Security scan (no HIGH severity)
python tooling/security-scan.py skills/my-new-skill

# Gate 3: Smoke tests pass
python skills/my-new-skill/tests/smoke.py

# Gate 4: Eval coverage check (dry-run)
python tooling/run-evals.py skills/my-new-skill
```

All four gates must pass. `create-skill.py` automatically runs Gates 1 and 2 after scaffolding.

---

## PR Checklist

- [ ] `validate-skill.py` → 0 errors, 0 warnings
- [ ] `security-scan.py` → CLEAN
- [ ] `tests/smoke.py` → All PASSED
- [ ] `evals/evals.json` → Has at least 1 `should_trigger: false` case
- [ ] `manifest.yaml` has `license`, `activation`, `trigger_keywords`, `trigger_contexts`
- [ ] `SKILL.md` has YAML frontmatter + `# /skill-name` slash header + `## Trigger` section
- [ ] All `TODO` placeholders replaced
- [ ] `CHANGELOG.md` documents the new version

---

## See Also

- [`docs/architecture.md`](architecture.md) — system design and 3-tier asset model
- [`docs/import-guide.md`](import-guide.md) — how agents load skills
- [`shared/conventions/folder-contract.md`](../shared/conventions/folder-contract.md) — authoritative folder rules
- [`shared/schemas/manifest.schema.yaml`](../shared/schemas/manifest.schema.yaml) — manifest schema v2.0.0
