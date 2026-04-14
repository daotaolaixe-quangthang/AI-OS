# Naming Conventions — mitmproxy-traffic-capture

## Capture Files

```
captures/
├── capture_YYYYMMDD_HHMMSS.json          ← raw traffic (sanitized)
├── capture_YYYYMMDD_HHMMSS_analysis.md   ← human-readable report
└── README.md                              ← session notes
```

Date format: `20260414_115300` (no hyphens or colons in filename).

---

## Context Files

When starting a new project, create a context file:
```
captures/context_<project-name>.md
```

Use lowercase with hyphens: `context_myapp-launcher.md`, `context_chrome-extension.md`

---

## Script Variables

In PowerShell, always use `$SKILL` to reference the scripts path:
```powershell
$SKILL = "AI-OS\skills\mitmproxy-traffic-capture\scripts"
```

In bash:
```bash
SKILL="AI-OS/skills/mitmproxy-traffic-capture/scripts"
```

---

## Report Sections

All analysis reports must use these section names in order:
1. `## Summary`
2. `## Discovered Endpoints`
3. `## Authentication Mechanism`
4. `## Notable Findings`
5. `## Error Responses`
6. `## Recommendations`
