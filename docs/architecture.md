# Architecture — AI-OS

---

## Overview

AI-OS is a **monorepo of self-contained AI skill modules**.

```
AI-OS/
├── registry/          ← Skill discovery index (yaml)
├── skills/            ← Skill modules (one folder = one skill)
├── bundles/           ← Preset skill groups
├── shared/            ← Shared schemas and conventions
├── tooling/           ← CLI tools (create, validate, index)
└── docs/              ← Documentation
```

---

## Design Principles

1. **Import by folder path** — `skills/mitmproxy-traffic-capture` is a complete unit
2. **No full-repo context** — agents never need to load the entire monorepo
3. **Self-contained per skill** — each skill can operate standalone
4. **Agent-agnostic** — adapter layer handles per-agent differences
5. **Scale to hundreds of skills** — manifest + registry enable discovery without context bloat

---

## Skill Module Structure

```
skill-name/
├── SKILL.md           ← AI entrypoint (reasoning layer)
├── manifest.yaml      ← Machine-readable metadata
├── README.md          ← Human-readable import guide
├── CHANGELOG.md       ← Version history
├── install.sh         ← Cross-platform installer (14 platforms)
├── agents/            ← Per-agent adapters
│   ├── claude.md
│   ├── google-antigravity.md
│   ├── cline.md
│   ├── continue.md
│   └── codex.md
├── rules/             ← Policy (reasoning layer)
├── workflows/         ← Step-by-step execution (reasoning layer)
├── references/        ← Technical depth on demand (reasoning layer)
├── scripts/           ← Deterministic execution (execution layer)
├── templates/         ← Output templates (execution layer)
├── tests/             ← Smoke tests (execution layer)
├── evals/             ← Invocation quality test cases (evals.json)
├── examples/          ← Sample tasks and outputs (static layer)
└── assets/            ← Static files (static layer)
```

---

## The Three Asset Layers

| Layer | Files | Purpose |
|-------|-------|---------|
| **Reasoning** | SKILL.md, rules/, workflows/, references/ | AI reads to understand and decide |
| **Execution** | scripts/, templates/, tests/ | AI uses to produce deterministic output |
| **Static** | assets/, examples/ | Reference material, fixtures |

Agents should **load lazily** — only load the layer and files needed for the current task.

---

## Loading Contract

When an agent imports a skill, the official loading order is:

```
1. manifest.yaml
2. SKILL.md
3. agents/<agent>.md
4. workflows/<relevant>.md
5. references/ (on demand)
6. scripts/ / templates/ (on demand)
```

This contract is defined in `docs/import-guide.md` and reiterated in every `SKILL.md`.

---

## Registry Design

The registry provides skill **discovery** without loading skill content:

```
registry/
├── skills-index.yaml        ← Master list: name, path, version, tags
├── tags-index.yaml          ← Tag → skills mapping
├── bundles-index.yaml       ← Bundle → skills mapping
└── compatibility-matrix.yaml ← Agent capabilities per skill
```

The registry does **not** replace the skill folder. It only indexes them.

---

## Bundle Design

Bundles are **preset reference lists**, not packages:

```yaml
# bundles/mobile-debugging-starter.yaml
skills:
  - mitmproxy-traffic-capture
  - apk-static-recon
  - http-replay-analysis
```

To use a bundle: install the referenced skill folders into your project.
Bundles do **not** create dependencies between skills.

---

## Tooling

| Tool | Purpose |
|------|---------|
| `tooling/create-skill.py` | Scaffold new skill (Schema v2.0.0 compliant, auto-runs quality gates) |
| `tooling/validate-skill.py` | Validate skill structure + manifest (20+ checks, 0 errors required) |
| `tooling/security-scan.py` | Scan for API keys, code injection, sensitive files |
| `tooling/staleness-check.py` | Check review dates and dependency URL health |
| `tooling/skill-registry.py` | Registry CLI: generate, list, search, info, validate-all, stale |
| `tooling/run-evals.py` | Dry-run eval coverage check (shows invocation test cases) |
| `tooling/generate-index.py` | **[DEPRECATED]** Delegates to `skill-registry.py generate` |

---

## Scalability

This architecture scales because:
- **Registry** provides O(1) skill lookup by name or tag
- **Lazy loading** prevents context bloat even with 100+ skills
- **Self-contained skills** allow agents to work with 1 skill without loading others
- **Manifest** allows tooling to operate on skills without reading content files
