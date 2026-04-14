# Folder Contract — AI-OS Skill Module Standard
**Version:** 2.0.0 | **Updated:** 2026-04-14  
**Schema:** `shared/schemas/manifest.schema.yaml`  
**Validate:** `python tooling/validate-skill.py <skill-path>`

Every skill folder in `skills/` MUST conform to this contract.
This document is the authoritative reference for skill authors and tooling.

---

## Quick Reference

```bash
# Create a new skill (auto-scaffolds contract-compliant structure)
python tooling/create-skill.py --name my-skill-name

# Validate a skill against this contract
python tooling/validate-skill.py skills/my-skill-name

# Security scan
python tooling/security-scan.py skills/my-skill-name

# Check staleness (review date + dependency health)
python tooling/staleness-check.py skills/my-skill-name --check-deps
```

---

## Required Structure (Minimum Viable Skill)

```
skill-name/
├── SKILL.md                  ← AI entrypoint (REQUIRED)
├── manifest.yaml             ← Machine-readable metadata (REQUIRED)
├── README.md                 ← Human-readable import guide (REQUIRED)
├── CHANGELOG.md              ← Version history (REQUIRED)
├── agents/                   ← Agent adapters — min: claude.md + google-antigravity.md
├── rules/
│   └── safety.md             ← Operational safety rules (REQUIRED)
├── workflows/
│   └── 01-*.md               ← At least one numbered workflow (REQUIRED)
└── references/
    └── output-schema.md      ← Mandatory output contract (REQUIRED)
```

## Recommended Structure (Full Skill)

```
skill-name/
├── ...required files above...
├── agents/
│   ├── claude.md             ← REQUIRED
│   ├── google-antigravity.md ← REQUIRED
│   ├── cline.md              ← Recommended
│   ├── continue.md           ← Recommended
│   └── codex.md              ← Recommended
├── rules/
│   ├── safety.md             ← REQUIRED
│   ├── boundaries.md
│   ├── naming.md
│   └── data-handling.md
├── workflows/
│   ├── 01-environment-setup.md
│   ├── 02-*.md
│   └── 05-cleanup.md         ← Always end with cleanup
├── references/
│   ├── output-schema.md      ← REQUIRED
│   ├── troubleshooting.md
│   └── concepts.md
├── scripts/                  ← Deterministic execution scripts
│   └── README.md             ← Quick start for scripts
├── templates/                ← Output templates
├── tests/
│   └── smoke.py              ← Automated smoke test
├── examples/
│   └── sample-task.md        ← Practical examples
├── assets/                   ← Static files (images, fixtures)
└── install.sh                ← Cross-platform installer (14 platforms)
```

---

## Naming Conventions

| Item | Convention | Example |
|------|-----------|---------| 
| Folder name | `kebab-case` | `mitmproxy-traffic-capture` |
| Workflow files | `NN-verb-noun.md` | `02-start-capture.md` |
| Rule files | `noun.md` | `safety.md`, `boundaries.md` |
| Reference files | `noun.md` | `output-schema.md`, `troubleshooting.md` |
| Agent adapters | `<agent-name>.md` | `claude.md`, `google-antigravity.md` |
| Scripts | `snake_case.py` / `kebab-case.sh` | `capture_addon.py`, `start-capture.sh` |

**Folder name rules:**
- Must be `kebab-case` (lowercase letters, numbers, hyphens)
- Must match `name` field in `manifest.yaml` exactly
- No consecutive hyphens (`--`)
- No leading or trailing hyphens

---

## SKILL.md Contract

### Required YAML Frontmatter (top of file)

```yaml
---
name: skill-name              # matches folder name + manifest.yaml name
description: >-               # ≤1024 chars, packed with trigger keywords
  What this skill does...
  Activates on phrases like: ...
license: MIT
activation: /skill-name       # slash invocation trigger
metadata:
  author: ...
  version: 1.0.0
  created: YYYY-MM-DD
  last_reviewed: YYYY-MM-DD
  review_interval_days: 90
---
```

### Required Sections (after frontmatter)

```markdown
# /skill-name — Short Description    ← Header must start with slash invocation

## Objective
...

## Read Order
1. manifest.yaml
2. SKILL.md (this file)
3. agents/<your-agent>.md
4. workflows/<relevant>.md
5. references/ (on demand)

## Operating Rules
...

## Deliverables
...
```

**Constraints:**
- Body must be ≤ 500 lines (target: 100-300)
- Detailed content belongs in `references/` — load on demand
- First heading after frontmatter: `# /skill-name — Short Description`

---

## manifest.yaml Contract

### Required Fields

```yaml
name: skill-name              # kebab-case, matches folder name, ≤64 chars
version: 1.0.0                # semver MAJOR.MINOR.PATCH
license: MIT                  # SPDX identifier — REQUIRED as of v2.0
activation: /skill-name       # slash invocation — REQUIRED as of v2.0
description: >                # 20–1024 chars
  ...
entrypoint: SKILL.md          # always SKILL.md
readme: README.md             # always README.md
tags: [tag1, tag2]            # ≥1 tag, kebab-case
platforms: [windows, linux]   # enum: windows|linux|macos|docker|android|ios|any
agent_compatibility: [claude, google-antigravity]  # ≥1 agent
recommended_files: [...]      # ordered load list
inputs: [...]                 # what the skill expects
outputs: [...]                # what the skill produces
dependencies: {}              # see structure below
entry_workflows: [...]        # ordered, most-used first
status: stable                # enum: planned|draft|stable|deprecated
```

### Optional but Recommended Fields

```yaml
changelog: CHANGELOG.md

metadata:                     # Enables staleness tracking
  author: Name
  created: YYYY-MM-DD
  last_reviewed: YYYY-MM-DD
  review_interval_days: 90    # Days between required reviews

asset_layers:                 # 3-tier model declaration
  reasoning: [SKILL.md, rules/, workflows/, references/]
  execution: [scripts/, templates/, tests/]
  static: [assets/, examples/]
```

### Dependencies Structure (v2.0)

```yaml
dependencies:
  external:                   # Used by staleness-check.py --check-deps
    - url: https://docs.example.com/
      name: Example Docs
      type: docs              # enum: api|docs|package|service|other
    - url: https://pypi.org/pypi/package/json
      name: Package on PyPI
      type: api
  required_tools:
    - python >= 3.9
    - mitmproxy >= 10.0
  optional_tools:
    - powershell (Windows)
  internal:                   # Other AI-OS skills this skill depends on
    - other-skill-name
```

---

## Asset Layer Separation

Every manifest must declare `asset_layers` to make the 3-tier model explicit:

| Layer | Files | Agent loads when... |
|-------|-------|---------------------|
| **Reasoning** | `SKILL.md`, `rules/`, `workflows/`, `references/` | Understanding and deciding |
| **Execution** | `scripts/`, `templates/`, `tests/` | Producing deterministic output |
| **Static** | `assets/`, `examples/` | Reference or fixture needed |

**Lazy loading principle:** Agents load only what's needed for the current task step.

---

## Self-Containment Rule

A skill **MAY** reference files in `shared/` but MUST:
1. Declare the dependency in `manifest.yaml` under `dependencies.internal`
2. Inline or copy any **critical** content needed for standalone operation
3. Never require `shared/` files for the skill to be understandable in isolation

---

## Quality Gates

Every skill must pass all three gates before being considered `stable`:

```bash
# Gate 1: Structure + manifest compliance
python tooling/validate-skill.py skills/<skill-name>   # 0 errors required

# Gate 2: No secrets or dangerous patterns
python tooling/security-scan.py skills/<skill-name>    # Status: CLEAN required

# Gate 3: Smoke test passes
python skills/<skill-name>/tests/smoke.py              # PASSED required
```

---

## Versioning

Follow semantic versioning in `manifest.yaml` and `CHANGELOG.md`:

| Change type | Version bump | Example |
|-------------|-------------|---------|
| Breaking change (folder rename, SKILL.md restructure) | MAJOR | `1.x.x` → `2.0.0` |
| Add workflow, reference, script, or agent adapter | MINOR | `2.0.x` → `2.1.0` |
| Fix bug, clarify content, update description | PATCH | `2.1.x` → `2.1.1` |
| Add `license`, `activation`, `metadata` fields | MINOR | `2.0.0` → `2.1.0` |

---

## Field Changelog

| Field | Added in Schema | Required? |
|-------|----------------|-----------|
| `name`, `version`, `description` | v1.0.0 | Required |
| `entrypoint`, `readme`, `tags` | v1.0.0 | Required |
| `platforms`, `agent_compatibility` | v1.0.0 | Required |
| `recommended_files`, `inputs`, `outputs` | v1.0.0 | Required |
| `dependencies`, `entry_workflows`, `status` | v1.0.0 | Required |
| `license` | **v2.0.0** | **Required** |
| `activation` | **v2.0.0** | **Required** |
| `metadata.author` | **v2.0.0** | Recommended |
| `metadata.created` | **v2.0.0** | Recommended |
| `metadata.last_reviewed` | **v2.0.0** | Recommended |
| `metadata.review_interval_days` | **v2.0.0** | Recommended |
| `dependencies.external[].url` | **v2.0.0** | Recommended |
| `asset_layers` | v1.1.0 | Recommended |
