# CHANGELOG — mitmproxy-traffic-capture

All notable changes to this skill are documented here.
Format: [version] - [date] - [summary]

---

## [2.0.0] - 2026-04-14

### Changed (Breaking)
- **Restructured** into AI-OS monorepo standard layout
- `rules/capture_traffic_rules.md` → split into `rules/safety.md`, `rules/boundaries.md`, `rules/naming.md`, `rules/data-handling.md`
- `workflows/capture_traffic.md` → split into 5 numbered workflow files
- Moved from `.agents/skills/mitmproxy_traffic_capture/` to `skills/mitmproxy-traffic-capture/`
- Skill folder renamed from `mitmproxy_traffic_capture` → `mitmproxy-traffic-capture` (kebab-case, monorepo standard)

### Added
- `manifest.yaml` — machine-readable skill metadata
- `SKILL.md` — concise AI entrypoint with decision tree
- `agents/` — adapters for: claude, google-antigravity, cline, continue, codex
- `workflows/01-environment-setup.md`
- `workflows/02-start-capture.md`
- `workflows/02b-fake-response.md`
- `workflows/03-sanitize-records.md`
- `workflows/04-analyze-findings.md`
- `workflows/05-cleanup.md`
- `references/output-schema.md`
- `references/troubleshooting.md`
- `references/concepts.md`
- `references/setup.md`

### Retained (migrated)
- All script logic from previous `scripts/` folder
- Rule content from `capture_traffic_rules.md`
- Workflow content from `capture_traffic.md`

---

## [1.1.0] - 2026-04-13

### Added
- Method B enhanced: `start_capture.bat` now waits 7s for mitmproxy ready
- `toggle_proxy.bat` for quick proxy on/off toggle
- `_cleanup.ps1` emergency cleanup script
- PyInstaller/Qt6 bundled SSL section (RULE 03 / BƯỚC 3E)
- Method C: Proxifier TCP-level capture fallback

### Fixed
- Transparent mode cleanup: added iptables -D commands
- Port conflict detection: RULE 12

---

## [1.0.0] - 2026-04-13 (Initial)

- Core skill with capture_addon.py, analyze.py, fake_addon.py, cdp_capture.py
- Windows (Mode 1, Mode 2, start_capture.bat) + Linux (Mode 1, Mode 3) support
- 12 operating rules
- Decision tree for platform + mode selection
