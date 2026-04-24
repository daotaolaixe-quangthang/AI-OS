# AI-OS — Modular AI Skill Monorepo

> **Build your repo like a toolbox, not a warehouse.**  
> Each skill is a tool. Pick exactly what you need.

<!-- ⚠️ Pre-publication: Replace YOUR_ORG with your GitHub org/username before making this repo public -->
[![Quality Gates](https://github.com/YOUR_ORG/AI-OS/actions/workflows/validate.yml/badge.svg)](https://github.com/YOUR_ORG/AI-OS/actions/workflows/validate.yml)
[![Skills](https://img.shields.io/badge/skills-2-blue)](#available-skills)
[![Schema](https://img.shields.io/badge/schema-v2.0.0-green)](shared/schemas/manifest.schema.yaml)
[![License](https://img.shields.io/badge/license-MIT-brightgreen)](LICENSE)

---

## What is AI-OS?

AI-OS is a **monorepo of self-contained AI skill modules**.  
Each skill lives in its own folder and can be loaded directly by any AI agent or IDE tool — no full-repo context required.

Every skill ships with:
- **`manifest.yaml`** — machine-readable metadata (schema v2.0.0)
- **`SKILL.md`** — AI entrypoint with slash invocation (`/skill-name`)
- **`install.sh`** — cross-platform installer for 14 AI tools
- **`tests/smoke.py`** — zero-dependency smoke tests

---

## Repository Structure

```
AI-OS/
├── README.md
├── registry/
│   ├── skills-index.json          ← Auto-generated skill index
│   ├── tags-index.json            ← Tag lookup index
│   ├── bundles-index.yaml         ← Skill bundle definitions
│   └── compatibility-matrix.yaml
├── skills/                        ← One folder = one self-contained skill
│   └── mitmproxy-traffic-capture/
│       ├── manifest.yaml          ← Schema v2.0.0 metadata
│       ├── SKILL.md               ← AI entrypoint (/mitmproxy-traffic-capture)
│       ├── install.sh             ← Cross-platform installer (14 platforms)
│       ├── agents/                ← Per-agent adapters (Claude, Gemini, Cline...)
│       ├── workflows/             ← Step-by-step execution guides
│       ├── references/            ← Deep-dive technical content (loaded on demand)
│       ├── tests/smoke.py         ← Zero-dependency smoke tests
│       └── examples/              ← Usage examples
├── tooling/                       ← CLI quality gate tools
│   ├── create-skill.py            ← Scaffold new skill (Schema v2.0.0 compliant)
│   ├── validate-skill.py          ← 20+ manifest & structure checks
│   ├── security-scan.py           ← API key & code injection scanner
│   ├── staleness-check.py         ← Review date + dependency health checker
│   ├── skill-registry.py          ← Registry CLI (list, search, info, stale...)
│   ├── install-template.sh        ← POSIX installer template (14 platforms)
│   └── generate-index.py          ← [DEPRECATED] → use skill-registry.py generate
├── scripts/
│   ├── bootstrap.sh               ← POSIX quick install (curl one-liner)
│   └── bootstrap.ps1              ← PowerShell Windows equivalent
├── shared/                        ← Shared schemas, conventions, prompts, utils
├── bundles/                       ← Preset skill groups
├── .github/workflows/
│   └── validate.yml               ← CI/CD: validate + security + smoke on PR
└── docs/                          ← Architecture, authoring guide, import guide
```

---

## Quick Start — Use a Skill

### Option A: One-liner Install
```bash
# Unix/macOS/Linux  (replace YOUR_ORG with your GitHub org before publishing)
curl -fsSL https://raw.githubusercontent.com/YOUR_ORG/AI-OS/main/scripts/bootstrap.sh | sh

# Windows PowerShell
irm https://raw.githubusercontent.com/YOUR_ORG/AI-OS/main/scripts/bootstrap.ps1 | iex
```

### Option B: Install specific skill
```bash
git clone https://github.com/YOUR_ORG/AI-OS   # replace YOUR_ORG with your GitHub org
cd AI-OS/skills/mitmproxy-traffic-capture
sh install.sh                 # auto-detects AI tools on your system
sh install.sh --list          # see 14 supported platforms
sh install.sh --dry-run       # preview without making changes

# --- Scoped: install for ONE AI tool only ---
sh install.sh --ai-tool antigravity           # → ~/.gemini/antigravity/skills/
sh install.sh --ai-tool cline                 # → <current-project>/.clinerules/skills/

# --- Scoped: install into a SPECIFIC project ---
sh install.sh --project /path/to/my-project
sh install.sh --project --ai-tool cursor_project  # current dir, Cursor only
sh install.sh --project /path/to/project --ai-tool cline
```

### Option C: Direct import
Point your AI agent to the skill folder:
```
AI-OS/skills/<skill-name>
```

**Agent loading order:**
1. Read `manifest.yaml` — metadata & activation (`/skill-name`)
2. Read `SKILL.md` — AI entrypoint
3. Read `agents/<your-agent>.md` — agent-specific adapter
4. Follow `workflows/` — step-by-step execution
5. Reference `references/` — technical depth on demand

---

## Available Skills

Full index: [`registry/skills-index.json`](registry/skills-index.json)

```bash
python tooling/skill-registry.py list
python tooling/skill-registry.py search proxy
python tooling/skill-registry.py info mitmproxy-traffic-capture
python tooling/skill-registry.py info video-multimodal-package
```

| Skill | Activation | Description | Tags |
|-------|-----------|-------------|------|
| [mitmproxy-traffic-capture](skills/mitmproxy-traffic-capture) | `/mitmproxy-traffic-capture` | Capture, sanitize, replay & analyze HTTP/HTTPS traffic | traffic, proxy, debug, ssl |
| [video-multimodal-package](skills/video-multimodal-package) | `/video-multimodal-package` | Package local video into selected frames, transcript, timeline, and summary artifacts for AI agents | video, multimodal, transcript, timeline |

---

## Supported AI Platforms (14)

Skills install to any combination of:

| Platform | Config Path | Notes |
|----------|-------------|-------|
| Claude Code | `~/.claude/skills/` | Anthropic |
| Cursor | `.cursor/rules/skills/` | Project-level |
| GitHub Copilot | `.github/instructions/` | |
| Windsurf | `~/.codeium/windsurf/skills/` | Codeium |
| Cline | `.clinerules/skills/` | VS Code |
| Gemini CLI | `~/.gemini/skills/` | Google |
| Kiro | `.kiro/skills/` | Amazon |
| Trae | `.trae/skills/` | |
| Roo | `.roo/skills/` | |
| Goose | `~/.config/goose/skills/` | Block |
| OpenCode | `~/.config/opencode/skills/` | |
| Universal | `~/.agents/skills/` | Emerging standard |
| Antigravity | `~/.gemini/antigravity/skills/` | Google DeepMind |
| VS Code | `.vscode/` | |

---

## Tooling — Quality Gates

Every skill must pass all three gates before merge:

```bash
# 1. Structural & schema validation (20+ checks)
python tooling/validate-skill.py skills/<skill>           # human output
python tooling/validate-skill.py skills/ --json           # CI/CD JSON

# 2. Security scan (API keys, code injection, sensitive files)
python tooling/security-scan.py skills/<skill>
python tooling/security-scan.py skills/ --json

# 3. Smoke tests (zero external dependencies)
python skills/<skill>/tests/smoke.py
```

### Registry CLI
```bash
python tooling/skill-registry.py generate     # rebuild registry JSON + YAML mirrors
python tooling/skill-registry.py list         # list all skills
python tooling/skill-registry.py list --tag proxy --status stable
python tooling/skill-registry.py search mitmproxy
python tooling/skill-registry.py info mitmproxy-traffic-capture
python tooling/skill-registry.py validate-all # run all quality gates
python tooling/skill-registry.py stale        # check review dates
python tooling/skill-registry.py stale --check-deps  # + HTTP dep check
```

### Create a New Skill
```bash
python tooling/create-skill.py --name my-new-skill
# Generates: manifest.yaml, SKILL.md, install.sh, agents/, workflows/,
#            references/, tests/smoke.py, examples/
# Auto-runs: validate-skill.py + security-scan.py (0 errors required)
```

### Staleness Tracking
```bash
python tooling/staleness-check.py skills/                     # Layer 1: review dates
python tooling/staleness-check.py skills/ --check-deps        # + Layer 2: HTTP URL check
python tooling/staleness-check.py skills/ --json              # JSON for CI/CD
# Exit codes: 0=fresh  1=overdue  2=dependency unreachable
```

### Eval Coverage (dry-run only — no live agent calls)
```bash
# Show invocation test cases for a skill
python tooling/run-evals.py skills/<skill>

# Example
python tooling/run-evals.py skills/mitmproxy-traffic-capture
# → Lists all test cases: expected TRIGGER / NO-TRIG, prompt previews
# ⚠️  Dry-run only — does NOT call any AI agent or external service
```

---

## CI/CD

Every pull request automatically runs [`.github/workflows/validate.yml`](.github/workflows/validate.yml):

| Step | Blocks merge? | Description |
|------|:---:|-------------|
| `validate-skill.py` | ✅ Yes | Schema + structure errors |
| `security-scan.py` | ✅ Yes (HIGH severity) | API keys, code injection |
| `staleness-check.py` | ⚠️ Warn only | Overdue review dates |
| Smoke tests | ✅ Yes | Per-skill `tests/smoke.py` |
| PR comment | — | Auto-posts results summary |

---

## manifest.yaml Schema v2.0.0

```yaml
name: my-skill                     # kebab-case, matches folder name
version: 1.0.0
license: MIT                       # required
activation: /my-skill              # slash invocation
description: >-                    # ≤1024 chars, keyword-rich
  What this skill does...
tags: [tag1, tag2]
platforms: [windows, linux, macos]
agent_compatibility: [claude, google-antigravity, cline, continue, codex]
status: stable                     # stable | beta | experimental | planned
entrypoint: SKILL.md
metadata:
  author: Your Name
  created: 2026-04-14
  last_reviewed: 2026-04-14
  review_interval_days: 90         # staleness tracking
dependencies:
  external:
    - url: https://docs.example.com
      name: Example Docs
      type: docs
  runtime:
    - python >= 3.9
```

---

## Contributing

See [`docs/authoring-guide.md`](docs/authoring-guide.md) for how to create a new skill.

**Checklist before submitting a PR:**
- [ ] `python tooling/validate-skill.py skills/<skill>` → 0 errors, 0 warnings
- [ ] `python tooling/security-scan.py skills/<skill>` → CLEAN
- [ ] `python skills/<skill>/tests/smoke.py` → All PASSED
- [ ] `manifest.yaml` has `license`, `activation`, `metadata` block
- [ ] `SKILL.md` has YAML frontmatter + `# /skill-name` slash header + `## Trigger` section

---

## Design Principles

| Principle | Description |
|-----------|-------------|
| **Self-contained** | Each skill works standalone — no cross-skill imports |
| **Lazy loading** | Agents load only what they need (`references/` on demand) |
| **Adapter-first** | Agent-specific adapters in `agents/` — no one-size-fits-all |
| **Quality-gated** | Validate + security scan + smoke tests required on every merge |
| **Security-scanned** | Zero hardcoded secrets, no `eval()`/`exec()`, no shell injection |
| **Staleness-tracked** | `last_reviewed` + `review_interval_days` — alerts before expiry |
| **Zero external deps** | All tooling uses Python stdlib only — no `pip install` needed |
| **Output contracts** | Consistent, predictable deliverables per skill |

See [`docs/design-principles.md`](docs/design-principles.md) for the full rationale.
