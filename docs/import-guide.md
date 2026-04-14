# Import Guide — AI-OS Skills

This document explains how to import and use AI-OS skills in any agent or IDE.

---

## Method 1 — Direct Folder Import (Recommended)

Point your agent or IDE directly to the skill folder:

```
AI-OS/skills/mitmproxy-traffic-capture
```

**Loading contract — every agent follows this order:**

```
1. manifest.yaml          ← machine metadata, file map, dependencies
2. SKILL.md               ← AI entrypoint: objective, read order, rules
3. agents/<agent>.md      ← adapter for your specific agent
4. workflows/<N>-*.md     ← only the workflow matching the current task
5. references/            ← load on demand (output-schema, troubleshooting, etc.)
6. scripts/ / templates/  ← load when task requires execution
```

**Key principle:** Load **lazily**. Only load files relevant to the current task step.

---

## Method 2 — VS Code Workspace

Add the skill folder as a workspace folder:

```json
// .vscode/settings.json or workspace file
{
  "folders": [
    { "path": "." },
    { "path": "AI-OS/skills/mitmproxy-traffic-capture", "name": "skill: mitmproxy" }
  ]
}
```

Then the agent (Cline, Continue, etc.) can reference skill files directly.

---

## Method 3 — Symlink into Project

```powershell
# Windows (requires Developer Mode or Admin)
New-Item -ItemType SymbolicLink `
  -Path "my-project\.ai\skills\mitmproxy-traffic-capture" `
  -Target "AI-OS\skills\mitmproxy-traffic-capture"
```

```bash
# Linux/macOS
ln -s /path/to/AI-OS/skills/mitmproxy-traffic-capture \
      my-project/.ai/skills/mitmproxy-traffic-capture
```

---

## Method 4 — Bundle Install

Install a preset group of skills using a bundle:

> **Note:** A bundle install CLI tool is **planned** but not yet implemented.
> In the meantime, install the referenced skills individually:

```bash
# View bundle contents
cat AI-OS/bundles/mobile-debugging-starter.yaml

# Install each referenced skill manually
cd AI-OS/skills/mitmproxy-traffic-capture
sh install.sh          # auto-detects your AI tools
sh install.sh --list   # see 14 supported platforms
```

See `bundles/` directory for all available bundle definitions.

---

## Method 5 — Project-Scoped + AI-Tool-Scoped Install

Install a skill **only into a specific project** and/or **only for one specific AI tool**.
This is useful when you do not want to install globally to `~/.gemini/`, `~/.claude/`, etc.

### Flags

| Flag | Description |
|------|--------------|
| `--project PATH` | Install project-type platforms relative to `PATH` instead of `$PWD` |
| `--project` (bare) | Use current working directory as the project root (explicit) |
| `--ai-tool NAME` | Restrict installation to exactly one AI tool by platform name |

`--project` only affects **project-type platforms** (e.g. `cursor_project`, `cline`, `copilot`, `kiro`, `trae`, `roo`).
Home-type platforms (e.g. `antigravity`, `gemini`, `claude`, `windsurf`) are **not affected** by `--project` alone — use `--ai-tool` to target those.

### Examples

```bash
# --- Install for Antigravity only (into ~/.gemini/antigravity/skills/) ---
sh install.sh --ai-tool antigravity

# --- Install Cline rules into a SPECIFIC project (not current dir) ---
sh install.sh --ai-tool cline --project /path/to/my-project

# --- Install into the CURRENT project for Cursor IDE project rules ---
sh install.sh --ai-tool cursor_project --project

# --- Install all project-type tools into a specific project ---
sh install.sh --project /path/to/my-project

# --- Preview (dry-run) project-scoped Antigravity install ---
sh install.sh --ai-tool antigravity --dry-run

# --- From the skill folder via relative path ---
cd AI-OS/skills/mitmproxy-traffic-capture
sh install.sh --ai-tool antigravity
sh install.sh --project /path/to/my-project --ai-tool cline
```

### Platform Name Reference

Use these names with `--ai-tool` or `--platform`:

| Name | Type | Installs to |
|------|------|-------------|
| `antigravity` | home | `~/.gemini/antigravity/skills/<skill>/` |
| `claude` | home | `~/.claude/skills/<skill>/` |
| `gemini` | home | `~/.gemini/skills/<skill>/` |
| `windsurf` | home | `~/.codeium/windsurf/skills/<skill>/` |
| `goose` | home | `~/.config/goose/skills/<skill>/` |
| `opencode` | home | `~/.config/opencode/skills/<skill>/` |
| `universal` | home | `~/.agents/skills/<skill>/` |
| `cursor_project` | project | `<project>/.cursor/rules/skills/` |
| `cursor_user` | home | `~/.cursor/skills/<skill>/` |
| `cline` | project | `<project>/.clinerules/skills/` |
| `copilot` | project | `<project>/.github/instructions/` |
| `kiro` | project | `<project>/.kiro/skills/<skill>/` |
| `trae` | project | `<project>/.trae/skills/<skill>/` |
| `roo` | project | `<project>/.roo/skills/<skill>/` |

> **Tip:** Run `./install.sh --list` to see which platforms are currently detected on your system.

---

## Claude / Antigravity — Context Injection

When starting a session, provide the agent context like this:

```
# System prompt / first message
I'm pointing you to this skill:
  Path: AI-OS/skills/mitmproxy-traffic-capture

Please read the files in this order:
1. manifest.yaml
2. SKILL.md
3. agents/google-antigravity.md (or agents/claude.md)
4. Then follow the read order in SKILL.md
```

---

## Continue.dev — Context Providers

```
@file AI-OS/skills/mitmproxy-traffic-capture/SKILL.md
@file AI-OS/skills/mitmproxy-traffic-capture/workflows/02-start-capture.md
```

Or entire skill:
```
@folder AI-OS/skills/mitmproxy-traffic-capture
```

---

## Finding Skills

Search the registry:
```bash
# List all skills
python tooling/skill-registry.py list

# List stable skills with a specific tag
python tooling/skill-registry.py list --tag proxy --status stable

# Search by keyword
python tooling/skill-registry.py search mitmproxy
python tooling/skill-registry.py search "intercept traffic"

# Show full details for a skill
python tooling/skill-registry.py info mitmproxy-traffic-capture
```

Or read the registry JSON directly:
```bash
# Registry is JSON format (zero-dep, no yaml.safe_load needed)
cat registry/skills-index.json

# Filter with Python stdlib
python -c "
import json
idx = json.load(open('registry/skills-index.json'))
for s in idx['skills']:
    if 'proxy' in s.get('tags', []):
        print(s['name'], '-', s['description'][:60])
"
```
