# Design Principles — AI-OS

This document explains the rationale behind the 8 core design principles of AI-OS.

---

## 1. Self-contained

> *Each skill works standalone — no cross-skill imports*

Every skill folder is a complete unit. An agent can import `skills/mitmproxy-traffic-capture` and have everything it needs — no dependency on sibling skills, no requirement to load the repo root.

**Why:** Agents have limited context windows. Loading one skill should never pull in unrelated content. Self-containment also makes individual skills distributable and testable in isolation.

**Implementation:** Skills may reference `shared/` for conventions, but must never require it to operate. Critical content is inlined in `SKILL.md` and `references/`.

---

## 2. Lazy Loading

> *Agents load only what they need (`references/` on demand)*

The loading contract has 5 steps. An agent working on a simple capture task loads `manifest.yaml` + `SKILL.md` + one workflow. It does NOT preload all scripts, all references, and all workflow files.

**Why:** Loading 20 files when 3 are needed wastes tokens, increases latency, and degrades response quality. With 100+ skills in a monorepo, eager loading becomes untenable.

**Implementation:** The 3-tier asset model separates Reasoning (always small), Execution (load when running), and Static (load as reference). SKILL.md is kept ≤ 300 lines.

---

## 3. Adapter-first

> *Agent-specific adapters in `agents/` — no one-size-fits-all*

Each skill ships with per-agent `.md` files: `claude.md`, `google-antigravity.md`, `cline.md`, `continue.md`, `codex.md`. Each adapter explains how that specific agent should load, execute, and tool-call the skill.

**Why:** Claude's context injection differs from Cline's `@file` system, which differs from Antigravity's MCP tool calls. A single loading instruction cannot be optimal for all.

**Implementation:** The `SKILL.md` read order starts with "Step 0 — Agent self-identify." Agents check `agents/<their-name>.md` before proceeding.

---

## 4. Quality-gated

> *Validate + security scan + smoke tests required on every merge*

Three gates must pass before a skill can be marked `stable` or merged:
1. `validate-skill.py` — schema + structure (0 errors)
2. `security-scan.py` — no hardcoded secrets, no `eval()`, no shell injection
3. `tests/smoke.py` — zero-dependency structural smoke test

**Why:** Without mandatory gates, documentation drifts from reality, credentials leak into skill files, and agents receive broken loading instructions.

**Implementation:** `.github/workflows/validate.yml` enforces all three gates on every PR. Violations block merge.

---

## 5. Security-scanned

> *Zero hardcoded secrets, no `eval()`/`exec()`, no shell injection*

`security-scan.py` checks every file in every skill for API key patterns, credential strings, dangerous code execution patterns, and shell injection risks.

**Why:** Skills are shared across teams and potentially public repos. A single leaked API key or injectable shell command can compromise entire pipelines.

**Implementation:** The scanner uses pattern matching on tokens, JWT patterns, private key headers, and dangerous Python/shell constructs. HIGH severity findings block merge.

---

## 6. Staleness-tracked

> *`last_reviewed` + `review_interval_days` — alerts before expiry*

Every `manifest.yaml` carries `metadata.last_reviewed` and `review_interval_days` (default: 90). `staleness-check.py` computes days-since-review and warns 14 days before the deadline.

**Why:** Skills rot. mitmproxy releases breaking changes. API endpoints move. A skill that was accurate in January may mislead agents in July.

**Implementation:** Layer 1 checks review dates. Layer 2 (`--check-deps`) performs live HTTP HEAD requests to all URLs in `dependencies.external` to verify they are still reachable.

---

## 7. Zero External Dependencies

> *All tooling uses Python stdlib only — no `pip install` needed*

Every tool in `tooling/` — `validate-skill.py`, `security-scan.py`, `staleness-check.py`, `skill-registry.py`, `create-skill.py`, `run-evals.py` — runs with Python 3.9+ stdlib only.

**Why:** `pip install` in CI/CD adds latency and fragility. Developers on restricted networks cannot run gated tooling. Zero-dep means "clone and run."

**Implementation:** The shared YAML parser (`_yaml_shared.py`) replaces PyYAML. JSON is used for registry files to avoid YAML parsing in non-tooling contexts.

---

## 8. Output Contracts

> *Consistent, predictable deliverables per skill*

Every skill defines its outputs in `manifest.yaml` under `outputs:` and in `references/output-schema.md`. Agents produce structured artifacts (JSON + Markdown) that conform to the schema.

**Why:** Without output contracts, different agents produce incompatible results for the same skill. Downstream tools (replay, analysis, reporting) cannot consume unpredictable formats.

**Implementation:** `references/output-schema.md` is a required file in every skill. The `validate-skill.py` enforces its presence. Agent adapters reference it explicitly.

---

## Summary Table

| Principle | Solves | Key File |
|-----------|--------|---------|
| Self-contained | Context bloat | `SKILL.md`, `references/` |
| Lazy loading | Token waste | Loading contract in `SKILL.md` |
| Adapter-first | Agent incompatibility | `agents/<name>.md` |
| Quality-gated | Documentation drift | `validate.yml`, `validate-skill.py` |
| Security-scanned | Credential leaks | `security-scan.py` |
| Staleness-tracked | Content rot | `staleness-check.py`, `manifest.yaml` |
| Zero external deps | Install friction | `_yaml_shared.py`, stdlib-only tooling |
| Output contracts | Unpredictable results | `references/output-schema.md` |

---

See [`docs/architecture.md`](architecture.md) for how these principles shape the monorepo structure.  
See [`shared/conventions/folder-contract.md`](../shared/conventions/folder-contract.md) for implementation rules.
