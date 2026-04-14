"""Unit tests for security-scan.py v1.0"""
import importlib.util
import json
import sys
import tempfile
from pathlib import Path

# Load security-scan.py by file path (dash in filename)
_script = Path(__file__).parent / "security-scan.py"
_spec = importlib.util.spec_from_file_location("security_scan", _script)
s = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(s)

passed = 0
failed = 0


def ok(label):
    global passed
    print(f"  [PASS] {label}")
    passed += 1


def fail(label, detail=""):
    global failed
    print(f"  [FAIL] {label}" + (f": {detail}" if detail else ""))
    failed += 1


def make_skill_dir(tmp: Path, content: str, filename: str = "script.py") -> Path:
    """Create a minimal skill dir with one file containing the given content."""
    (tmp / filename).write_text(content, encoding="utf-8")
    return tmp


# ── _is_text_file ─────────────────────────────────────────────────────────────
print("[GROUP] _is_text_file")

with tempfile.TemporaryDirectory() as tmpdir:
    td = Path(tmpdir)
    py_f = td / "test.py"
    py_f.write_text("print(1)", encoding="utf-8")
    assert s._is_text_file(py_f), ".py not text"
    ok(".py is text")

    png_f = td / "img.png"
    png_f.write_bytes(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR")
    assert not s._is_text_file(png_f), ".png not binary"
    ok(".png is binary")


# ── API key patterns ──────────────────────────────────────────────────────────
print()
print("[GROUP] API key patterns")

CASES = [
    ("OpenAI API key",   "api_key = \"sk-proj-abcdefghijklmnopqrstuvwxyz12\"\n",  "OpenAI"),
    ("AWS Key ID",       "key = \"AKIAIOSFODNN7EXAMPLE12345\"\n",                  "AWS"),
    ("GitHub PAT",       "token = \"ghp_abcdefghijklmnopqrstuvwxyz12345678\"\n",   "GitHub"),
    ("Google API key",   "k = \"AIzaSyB8FakeGoogleApiKey1234567890abc\"\n",        "Google"),
    ("Private key block","-----BEGIN RSA PRIVATE KEY-----\nMIIE\n",               "Private Key"),
    ("Anthropic key",    "key = \"sk-ant-" + "a" * 95 + "\"\n",                   "Anthropic"),
    ("Stripe LIVE key",  "key = \"" + "sk_live_" + "abcdefghijklmnopqrstuvwx\"\n", "Stripe"),
    ("Slack bot token",  "tok = \"xoxb-" + "a" * 55 + "\"\n",                    "Slack"),
    ("Bearer token",     "auth = \"Bearer eyJhbGciOiJSUzI1NiIsImtpZCI6IjE0ZGZF\"\n", "Bearer"),
]

for label, content, pattern_kw in CASES:
    with tempfile.TemporaryDirectory() as tmpdir:
        td = Path(tmpdir)
        (td / "secret.py").write_text(content, encoding="utf-8")
        result = s.security_scan(td)
        found = any(pattern_kw.lower() in i["pattern"].lower() for i in result["issues"])
        if found:
            ok(f"{label} detected")
        else:
            fail(f"{label} MISSED", str([i["pattern"] for i in result["issues"]]))


# ── Generic secret pattern ────────────────────────────────────────────────────
print()
print("[GROUP] Generic secret detection")

with tempfile.TemporaryDirectory() as tmpdir:
    td = Path(tmpdir)
    (td / "cfg.py").write_text(
        'config = {"api_key": "my-super-secret-key-value-123"}\n', encoding="utf-8"
    )
    result = s.security_scan(td)
    found = any("generic" in i["pattern"].lower() or "Generic" in i["pattern"] for i in result["issues"])
    if found:
        ok("Generic secret (api_key: value) detected")
    else:
        fail("Generic secret missed", str([i["pattern"] for i in result["issues"]]))


# ── Python danger patterns ────────────────────────────────────────────────────
print()
print("[GROUP] Python danger patterns")

PY_CASES = [
    ("eval()",              "result = eval(user_input)\n",                    "eval"),
    ("exec()",              'exec("import os")\n',                            "exec"),
    ("subprocess shell=True", 'subprocess.run(["ls"], shell=True)\n',        "subprocess"),
    ("pickle.loads()",      "data = pickle.loads(received)\n",               "pickle"),
    ("__import__()",        '__import__("os").system("ls")\n',               "__import__"),
]

for label, content, kw in PY_CASES:
    with tempfile.TemporaryDirectory() as tmpdir:
        td = Path(tmpdir)
        (td / "danger.py").write_text(content, encoding="utf-8")
        result = s.security_scan(td)
        found = any(kw.lower() in i["pattern"].lower() for i in result["issues"])
        if found:
            ok(f"{label} detected")
        else:
            fail(f"{label} MISSED", str([i["pattern"] for i in result["issues"]]))


# ── Sensitive file detection ──────────────────────────────────────────────────
print()
print("[GROUP] Sensitive file detection")

for fname in [".env", "credentials.json", "secrets.json", "serviceAccountKey.json"]:
    with tempfile.TemporaryDirectory() as tmpdir:
        td = Path(tmpdir)
        (td / fname).write_text("key=value\n", encoding="utf-8")
        result = s.security_scan(td)
        found = any(fname in i["file"] for i in result["issues"])
        if found:
            ok(f"{fname} flagged as sensitive")
        else:
            fail(f"{fname} NOT flagged", str(result["issues"]))


# ── Skip dirs ─────────────────────────────────────────────────────────────────
print()
print("[GROUP] Skip directory handling")

with tempfile.TemporaryDirectory() as tmpdir:
    td = Path(tmpdir)
    # Secret inside __pycache__ should be skipped
    cache = td / "__pycache__"
    cache.mkdir()
    (cache / "secret.py").write_text('key = "AKIAIOSFODNN7EXAMPLE12345"\n', encoding="utf-8")
    result = s.security_scan(td)
    found = any("__pycache__" in i.get("file", "") for i in result["issues"])
    if not found:
        ok("__pycache__/ skipped correctly")
    else:
        fail("__pycache__/ NOT skipped", str(result["issues"]))

    # Secret inside .git should be skipped
    git = td / ".git"
    git.mkdir()
    (git / "config").write_text('key = "AKIAIOSFODNN7EXAMPLE12345"\n', encoding="utf-8")
    result = s.security_scan(td)
    found = any(".git" in i.get("file", "") for i in result["issues"])
    if not found:
        ok(".git/ skipped correctly")
    else:
        fail(".git/ NOT skipped", str(result["issues"]))


# ── Issue object structure ────────────────────────────────────────────────────
print()
print("[GROUP] Issue object structure and sort order")

with tempfile.TemporaryDirectory() as tmpdir:
    td = Path(tmpdir)
    (td / "mix.py").write_text(
        'key = "AKIAIOSFODNN7EXAMPLE12345"\n'
        'eval(data)\n'
        'cfg = {"api_key": "my-secret-value-abc-xyz-123"}\n',
        encoding="utf-8",
    )
    result = s.security_scan(td)
    for issue in result["issues"]:
        assert "severity" in issue,    f"missing severity: {issue}"
        assert "file" in issue,        f"missing file: {issue}"
        assert "line" in issue,        f"missing line: {issue}"
        assert "pattern" in issue,     f"missing pattern: {issue}"
        assert "description" in issue, f"missing description: {issue}"
        assert issue["severity"] in ("high", "medium", "low"), f"bad severity: {issue}"
    ok(f"all {len(result['issues'])} issue objects have required fields")

    # Verify high comes before medium
    sevs = [i["severity"] for i in result["issues"]]
    high_idx  = next((i for i, s in enumerate(sevs) if s == "high"),   None)
    medium_idx = next((i for i, s in enumerate(sevs) if s == "medium"), None)
    if high_idx is not None and medium_idx is not None:
        assert high_idx < medium_idx, f"sort broken: high at {high_idx}, medium at {medium_idx}"
    ok("severity sort: high before medium")

    assert result["clean"] == (len(result["issues"]) == 0)
    ok("clean flag matches zero issues")


# ── Real skill: clean ─────────────────────────────────────────────────────────
print()
print("[GROUP] Integration — real skill")

skill_path = Path(__file__).parent.parent / "skills" / "mitmproxy-traffic-capture"
result = s.security_scan(skill_path)
if result["clean"]:
    ok("mitmproxy-traffic-capture: CLEAN")
else:
    # Show what was found
    for issue in result["issues"]:
        print(f"         [{issue['severity'].upper()}] {issue['file']}:{issue['line']} — {issue['pattern']}")
    fail("mitmproxy-traffic-capture has unexpected issues")


# ── JSON output structure ─────────────────────────────────────────────────────
print()
print("[GROUP] JSON output structure")

with tempfile.TemporaryDirectory() as tmpdir:
    td = Path(tmpdir)
    (td / "manifest.yaml").write_text("name: test\n")
    (td / "clean.py").write_text("print('hello')\n")
    result = s.security_scan(td)
    assert "clean" in result
    assert "issues" in result
    assert isinstance(result["issues"], list)
    ok("security_scan() return structure valid")


# ── Summary ───────────────────────────────────────────────────────────────────
print()
print("=" * 50)
print(f"  Results: {passed} passed, {failed} failed")
if failed == 0:
    print()
    print("[OK] All unit tests passed")
else:
    print()
    print("[FAIL] Some tests failed — review above")
    sys.exit(1)
