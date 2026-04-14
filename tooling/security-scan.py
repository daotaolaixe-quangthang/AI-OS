#!/usr/bin/env python3
"""
security-scan.py  v1.0 — AI-OS Skill Security Scanner
=======================================================
Scans a skill directory for hardcoded API keys, sensitive files, dangerous
Python code patterns, and AI-OS-specific security anti-patterns.

Zero external dependencies — pure Python stdlib only.

Usage:
    python tooling/security-scan.py skills/<skill-name>
    python tooling/security-scan.py skills/<skill-name> --json
    python tooling/security-scan.py skills/               (scan all skills)
    python tooling/security-scan.py skills/ --json

Exit codes:
    0  Clean  (no issues found)
    1  Issues found (one or more security issues detected)
"""

import json
import os
import re
import sys
from pathlib import Path

# ── Repo layout ───────────────────────────────────────────────────────────────
REPO_ROOT = Path(__file__).parent.parent

# ── File scanning config ──────────────────────────────────────────────────────
MAX_FILE_BYTES = 10 * 1024 * 1024   # 10 MB — skip very large files

TEXT_EXTENSIONS: set[str] = {
    ".py", ".md", ".txt", ".json", ".yaml", ".yml", ".toml", ".cfg",
    ".ini", ".sh", ".bat", ".ps1", ".bash", ".zsh", ".env", ".conf",
    ".xml", ".html", ".css", ".js", ".ts", ".jsx", ".tsx", ".sql",
    ".csv", ".rst", ".log", ".properties",
}

BINARY_EXTENSIONS: set[str] = {
    ".png", ".jpg", ".jpeg", ".gif", ".bmp", ".ico", ".svg", ".webp",
    ".pdf", ".zip", ".tar", ".gz", ".bz2", ".xz", ".rar", ".7z",
    ".exe", ".dll", ".so", ".dylib", ".whl", ".egg", ".pyc", ".pyo",
    ".class", ".o", ".a", ".lib",
    ".mp3", ".mp4", ".wav", ".avi", ".mov", ".mkv",
    ".ttf", ".otf", ".woff", ".woff2", ".eot",
    ".sqlite", ".db",
}

SKIP_DIRS: set[str] = {
    ".git", "__pycache__", "node_modules", ".venv", "venv", "env",
    ".pytest_cache", ".mypy_cache", "dist", "build",
    "chrome_profile", ".chrome", "captures",   # AI-OS specific
}

# ── Sensitive file names (anywhere in skill tree) ─────────────────────────────
SENSITIVE_FILES: dict[str, str] = {
    ".env":               "Environment file may contain secrets",
    ".env.local":         "Local environment file may contain secrets",
    ".env.production":    "Production environment file — likely contains real secrets",
    "credentials.json":   "Credentials file may contain API keys or passwords",
    "secrets.json":       "Secrets file may contain sensitive data",
    "api_keys.json":      "API keys file may contain hardcoded keys",
    "serviceAccountKey.json": "GCP service account key — high sensitivity",
    ".npmrc":             ".npmrc may contain auth tokens",
    ".pypirc":            ".pypirc may contain PyPI credentials",
    "id_rsa":             "SSH private key — critical sensitivity",
    "id_ed25519":         "SSH private key — critical sensitivity",
}

# ── API key / token patterns ──────────────────────────────────────────────────
# Each entry: (pattern_name, compiled_regex, description, severity)
API_KEY_PATTERNS: list[tuple[str, re.Pattern, str, str]] = [
    (
        "OpenAI API Key",
        re.compile(r"sk-[a-zA-Z0-9\-]{20,}"),
        "Hardcoded OpenAI API key detected (classic sk- or new sk-proj- format)",
        "high",
    ),
    (
        "OpenAI Org Key",
        re.compile(r"org-[a-zA-Z0-9]{20,}"),
        "Hardcoded OpenAI organisation ID detected",
        "medium",
    ),
    (
        "AWS Access Key ID",
        re.compile(r"AKIA[A-Z0-9]{16}"),
        "Hardcoded AWS access key ID detected",
        "high",
    ),
    (
        "AWS Secret Access Key",
        re.compile(r"(?i)aws.{0,20}secret.{0,20}['\"][0-9a-zA-Z/+]{40}['\"]"),
        "Possible hardcoded AWS secret access key",
        "high",
    ),
    (
        "GitHub Personal Access Token",
        re.compile(r"ghp_[a-zA-Z0-9_]{32,}"),
        "Hardcoded GitHub personal access token",
        "high",
    ),
    (
        "GitHub Fine-Grained Token",
        re.compile(r"github_pat_[a-zA-Z0-9_]{82}"),
        "Hardcoded GitHub fine-grained personal access token",
        "high",
    ),
    (
        "GitLab Personal Access Token",
        re.compile(r"glpat-[a-zA-Z0-9\-]{20}"),
        "Hardcoded GitLab personal access token",
        "high",
    ),
    (
        "Slack Bot Token",
        re.compile(r"xoxb-[a-zA-Z0-9\-]{50,}"),
        "Hardcoded Slack bot token",
        "high",
    ),
    (
        "Slack Token (generic)",
        re.compile(r"xox[bprs]-[a-zA-Z0-9\-]+"),
        "Hardcoded Slack token",
        "high",
    ),
    (
        "Google API Key",
        re.compile(r"AIza[0-9A-Za-z\-_]{30,}"),
        "Hardcoded Google API key detected",
        "high",
    ),
    (
        "Google OAuth Client Secret",
        re.compile(r"GOCSPX-[a-zA-Z0-9\-_]{28}"),
        "Hardcoded Google OAuth client secret",
        "high",
    ),
    (
        "Anthropic API Key",
        re.compile(r"sk-ant-[a-zA-Z0-9\-_]{95}"),
        "Hardcoded Anthropic/Claude API key",
        "high",
    ),
    (
        "Stripe Secret Key",
        re.compile(r"sk_live_[a-zA-Z0-9]{24,}"),
        "Hardcoded Stripe LIVE secret key — production credentials!",
        "high",
    ),
    (
        "Stripe Test Key",
        re.compile(r"sk_test_[a-zA-Z0-9]{24,}"),
        "Hardcoded Stripe test secret key",
        "medium",
    ),
    (
        "Generic Secret (key=value)",
        re.compile(
            r"""(?i)["\']?(api[_\-]?key|api[_\-]?secret|access[_\-]?token|secret[_\-]?key|"""
            r"""auth[_\-]?token|bearer[_\-]?token|password|passwd)["\']?\s*[:=]\s*["\'][^"\']{8,}["\']""",
        ),
        "Possible hardcoded secret (generic key/token/password pattern)",
        "medium",
    ),
    (
        "Bearer Token in String",
        re.compile(r"""["\']Bearer\s+[a-zA-Z0-9\-_\.]{20,}["\']"""),
        "Hardcoded Bearer token value in string literal",
        "medium",
    ),
    (
        "Private Key Block",
        re.compile(r"-----BEGIN (RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----"),
        "Private key block detected in file",
        "high",
    ),
]

# ── Python-specific dangerous patterns ────────────────────────────────────────
PYTHON_DANGER_PATTERNS: list[tuple[str, re.Pattern, str, str]] = [
    (
        "eval() usage",
        re.compile(r"\beval\s*\("),
        "Use of eval() can execute arbitrary code — avoid unless strictly necessary",
        "high",
    ),
    (
        "exec() usage",
        re.compile(r"\bexec\s*\("),
        "Use of exec() can execute arbitrary code — avoid unless strictly necessary",
        "high",
    ),
    (
        "os.system() with string concat",
        re.compile(r"os\.system\s*\([^)]*[\+f\"']"),
        "os.system() with string concatenation is vulnerable to shell injection",
        "high",
    ),
    (
        "subprocess shell=True",
        re.compile(r"subprocess\.(call|run|Popen)\s*\([^)]*shell\s*=\s*True"),
        "subprocess with shell=True is vulnerable to shell injection",
        "high",
    ),
    (
        "pickle.loads() usage",
        re.compile(r"\bpickle\s*\.\s*(loads?|Unpickler)\s*\("),
        "pickle.load() on untrusted data enables remote code execution",
        "high",
    ),
    (
        "__import__() dynamic import",
        re.compile(r"\b__import__\s*\("),
        "Dynamic imports via __import__() can load arbitrary modules",
        "medium",
    ),
    (
        "marshal.loads() usage",
        re.compile(r"\bmarshal\s*\.\s*loads?\s*\("),
        "marshal.loads() on untrusted data can execute arbitrary code",
        "medium",
    ),
    (
        "Hardcoded Windows user path",
        re.compile(r"""["\']C:\\\\Users\\\\[^\\\\]+\\\\"""),
        "Hardcoded Windows user path — may expose local username or sensitive path",
        "low",
    ),
]

# ── Shell / batch dangerous patterns ─────────────────────────────────────────
SHELL_DANGER_PATTERNS: list[tuple[str, re.Pattern, str, str]] = [
    (
        "curl piped to bash",
        re.compile(r"curl\s+.*\|\s*(ba)?sh"),
        "curl output piped to shell — supply chain risk (unless bootstrap patterns)",
        "medium",
    ),
    (
        "wget piped to bash",
        re.compile(r"wget\s+.*\|\s*(ba)?sh"),
        "wget output piped to shell — supply chain risk",
        "medium",
    ),
    (
        "chmod 777",
        re.compile(r"chmod\s+777"),
        "chmod 777 grants world-writable permissions — overly permissive",
        "low",
    ),
]

# ── Severity ordering ─────────────────────────────────────────────────────────
SEVERITY_ORDER = {"high": 0, "medium": 1, "low": 2}

# ── False positive indicators ─────────────────────────────────────────────────
# Lines containing these strings are skipped for generic API/secret patterns.
# High-confidence patterns (AWS AKIA, private key blocks) are NOT skipped.
FALSE_POSITIVE_INDICATORS: tuple[str, ...] = (
    "REDACTED",
    "***",
    ".fake",
    ".example",
    "placeholder",
    "YOUR_",
    "<your_",
    "<YOUR_",
    "example.com",
    "fake_token",
    "fake_key",
    "test_token",
    "dummy",
)

# Patterns that are HIGH confidence and should NOT be skipped (even if line has FP indicators)
NO_SKIP_PATTERNS: frozenset[str] = frozenset({
    "AWS Access Key ID",
    "Private Key Block",
    "Stripe Secret Key",
    "Anthropic API Key",
    "GitHub Personal Access Token",
    "GitHub Fine-Grained Token",
})


# ══════════════════════════════════════════════════════════════════════════════
# File scanning helpers
# ══════════════════════════════════════════════════════════════════════════════

def _is_text_file(file_path: Path) -> bool:
    """Determine if a file is text (and should be scanned)."""
    ext = file_path.suffix.lower()
    if ext in TEXT_EXTENSIONS:
        return True
    if ext in BINARY_EXTENSIONS:
        return False
    # Unknown extension — peek for null bytes
    try:
        with open(file_path, "rb") as f:
            chunk = f.read(1024)
        return b"\x00" not in chunk
    except (OSError, PermissionError):
        return False


def _scan_file(file_path: Path, skill_dir: Path) -> list[dict]:
    """
    Scan a single file for security issues.

    Returns a list of issue dicts with keys:
        severity, file, line, pattern, description
    """
    issues: list[dict] = []
    rel = str(file_path.relative_to(skill_dir))

    # Size guard
    try:
        if file_path.stat().st_size > MAX_FILE_BYTES:
            return issues
    except OSError:
        return issues

    if not _is_text_file(file_path):
        return issues

    try:
        lines = file_path.read_text(encoding="utf-8", errors="replace").splitlines()
    except (OSError, PermissionError):
        return issues

    ext = file_path.suffix.lower()
    is_python = ext == ".py"
    is_shell  = ext in (".sh", ".bash", ".zsh", ".bat", ".ps1")

    for line_num, line in enumerate(lines, start=1):
        # Skip comment-only lines in Python (avoids false positives in examples)
        stripped = line.strip()
        is_comment = (
            (is_python and stripped.startswith("#")) or
            (is_shell  and stripped.startswith("#"))
        )

        # API key patterns — all text files, including comments (comments can leak too)
        line_upper = line.upper()
        is_likely_fp = any(ind.upper() in line_upper for ind in FALSE_POSITIVE_INDICATORS)

        for pname, regex, desc, sev in API_KEY_PATTERNS:
            # Skip false-positive-looking lines for non-critical patterns
            if is_likely_fp and pname not in NO_SKIP_PATTERNS:
                continue
            if regex.search(line):
                issues.append({
                    "severity":    sev,
                    "file":        rel,
                    "line":        line_num,
                    "pattern":     pname,
                    "description": desc,
                })

        # Python danger patterns — only .py files, skip comment lines for low-risk patterns
        if is_python:
            for pname, regex, desc, sev in PYTHON_DANGER_PATTERNS:
                if is_comment and sev == "low":
                    continue
                if regex.search(line):
                    issues.append({
                        "severity":    sev,
                        "file":        rel,
                        "line":        line_num,
                        "pattern":     pname,
                        "description": desc,
                    })

        # Shell danger patterns — .sh / .bat / .ps1
        if is_shell:
            for pname, regex, desc, sev in SHELL_DANGER_PATTERNS:
                if regex.search(line):
                    issues.append({
                        "severity":    sev,
                        "file":        rel,
                        "line":        line_num,
                        "pattern":     pname,
                        "description": desc,
                    })

    return issues


# ══════════════════════════════════════════════════════════════════════════════
# Core scanner
# ══════════════════════════════════════════════════════════════════════════════

def security_scan(skill_path: str | Path) -> dict:
    """
    Perform a full security scan of a skill directory.

    Returns:
        {
            "clean":  bool,
            "issues": [
                {
                    "severity":    "high" | "medium" | "low",
                    "file":        "relative/path/to/file",
                    "line":        int (0 = file-level issue),
                    "pattern":     "Pattern Name",
                    "description": "Human-readable description",
                }
            ]
        }
    """
    issues: list[dict] = []
    skill_dir = Path(skill_path).resolve()

    # ── Directory checks ──────────────────────────────────────────────────────
    if not skill_dir.exists():
        return {
            "clean": False,
            "issues": [{
                "severity":    "high",
                "file":        str(skill_dir),
                "line":        0,
                "pattern":     "path_not_found",
                "description": f"Path does not exist: {skill_dir}",
            }],
        }

    if not skill_dir.is_dir():
        return {
            "clean": False,
            "issues": [{
                "severity":    "high",
                "file":        str(skill_dir),
                "line":        0,
                "pattern":     "not_a_directory",
                "description": f"Path is not a directory: {skill_dir}",
            }],
        }

    # ── Sensitive files (anywhere in tree) ────────────────────────────────────
    for root, dirs, files in os.walk(skill_dir):
        root_path = Path(root)
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]

        for filename in files:
            if filename in SENSITIVE_FILES:
                rel = str((root_path / filename).relative_to(skill_dir))
                issues.append({
                    "severity":    "high",
                    "file":        rel,
                    "line":        0,
                    "pattern":     "Sensitive file",
                    "description": SENSITIVE_FILES[filename],
                })

    # ── Content scanning ──────────────────────────────────────────────────────
    for root, dirs, files in os.walk(skill_dir):
        root_path = Path(root)
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]

        for filename in files:
            file_path = root_path / filename
            file_issues = _scan_file(file_path, skill_dir)
            issues.extend(file_issues)

    # ── Sort: high → medium → low, then file + line ───────────────────────────
    issues.sort(key=lambda x: (
        SEVERITY_ORDER.get(x["severity"], 9),
        x["file"],
        x["line"],
    ))

    return {
        "clean":  len(issues) == 0,
        "issues": issues,
    }


# ══════════════════════════════════════════════════════════════════════════════
# Output formatters
# ══════════════════════════════════════════════════════════════════════════════

def _print_human(result: dict, label: str) -> None:
    """Print scan results in human-readable format."""
    clean = result["clean"]
    issues = result["issues"]

    print(f"\n[SCAN]  {label}")

    if clean:
        print("        Status  : CLEAN")
        print("        No security issues found.")
        return

    high   = sum(1 for i in issues if i["severity"] == "high")
    medium = sum(1 for i in issues if i["severity"] == "medium")
    low    = sum(1 for i in issues if i["severity"] == "low")

    print(f"        Status  : ISSUES FOUND ({len(issues)})")
    print(f"        Severity: HIGH={high}  MEDIUM={medium}  LOW={low}")

    for issue in issues:
        sev  = issue["severity"].upper().ljust(6)
        loc  = issue["file"]
        if issue["line"] > 0:
            loc += f":{issue['line']}"
        print(f"\n  [{sev}] {loc}")
        print(f"           Pattern : {issue['pattern']}")
        print(f"           Detail  : {issue['description']}")


# ══════════════════════════════════════════════════════════════════════════════
# CLI entry point
# ══════════════════════════════════════════════════════════════════════════════

def main() -> None:
    if len(sys.argv) < 2:
        print(
            "Usage:\n"
            "  python tooling/security-scan.py skills/<skill-name>\n"
            "  python tooling/security-scan.py skills/<skill-name> --json\n"
            "  python tooling/security-scan.py skills/\n"
            "  python tooling/security-scan.py skills/ --json\n"
            "\nExit codes: 0 = clean  |  1 = issues found",
            file=sys.stderr,
        )
        sys.exit(1)

    target   = Path(sys.argv[1])
    use_json = "--json" in sys.argv

    if not target.is_absolute():
        target = REPO_ROOT / target

    if not target.exists():
        print(f"[ERROR] Path not found: {target}", file=sys.stderr)
        sys.exit(1)

    # Single skill or directory of skills
    if (target / "manifest.yaml").exists():
        skill_dirs = [target]
    else:
        skill_dirs = sorted(
            d for d in target.iterdir() if d.is_dir() and not d.name.startswith(".")
        )

    total_issues = 0

    if use_json:
        # ── JSON output ───────────────────────────────────────────────────────
        all_results: dict = {}
        for skill_dir in skill_dirs:
            r = security_scan(skill_dir)
            all_results[skill_dir.name] = r
            total_issues += len(r["issues"])

        high   = sum(1 for r in all_results.values() for i in r["issues"] if i["severity"] == "high")
        medium = sum(1 for r in all_results.values() for i in r["issues"] if i["severity"] == "medium")
        low    = sum(1 for r in all_results.values() for i in r["issues"] if i["severity"] == "low")

        print(json.dumps({
            "summary": {
                "skills_scanned":  len(skill_dirs),
                "total_issues":    total_issues,
                "high":            high,
                "medium":          medium,
                "low":             low,
                "all_clean":       total_issues == 0,
            },
            "skills": all_results,
        }, indent=2))

    else:
        # ── Human output ──────────────────────────────────────────────────────
        high   = 0
        medium = 0
        low    = 0

        for skill_dir in skill_dirs:
            r = security_scan(skill_dir)
            total_issues += len(r["issues"])
            high   += sum(1 for i in r["issues"] if i["severity"] == "high")
            medium += sum(1 for i in r["issues"] if i["severity"] == "medium")
            low    += sum(1 for i in r["issues"] if i["severity"] == "low")
            _print_human(r, skill_dir.name)

        sep = "=" * 55
        print(f"\n{sep}")
        print(f"  Skills scanned  : {len(skill_dirs)}")
        print(f"  Total issues    : {total_issues}")
        if total_issues > 0:
            print(f"  Severity        : HIGH={high}  MEDIUM={medium}  LOW={low}")

        if total_issues == 0:
            print("\n[OK] All skills CLEAN — no security issues found")
        else:
            print(f"\n[WARN] Review and remediate the issues above")

    sys.exit(0 if total_issues == 0 else 1)


if __name__ == "__main__":
    main()
