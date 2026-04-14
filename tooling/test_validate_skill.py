"""Unit tests for validate-skill.py v2.0"""
import sys
import importlib.util
from pathlib import Path

# Load validate-skill.py by file path (filename has dash, can't use normal import)
_script = Path(__file__).parent / "validate-skill.py"
_spec = importlib.util.spec_from_file_location("validate_skill", _script)
v = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(v)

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


# ── YAML parser ───────────────────────────────────────────────────────────────
print("[GROUP] YAML minimal parser")
m = v._parse_yaml_minimal("""
name: test-skill
version: 1.0.0
license: MIT
activation: /test-skill
description: Hello world description text
tags:
  - tag1
  - tag2
platforms: [windows, linux]
status: stable
metadata:
  author: Tester
  created: 2026-01-01
  last_reviewed: 2026-01-01
  review_interval_days: 90
""")

assert m.get("name") == "test-skill",          f"name={m.get('name')}"
assert m.get("license") == "MIT"
assert m.get("activation") == "/test-skill"
assert m.get("version") == "1.0.0"
assert isinstance(m.get("tags"), list),        f"tags={m.get('tags')}"
assert len(m.get("tags", [])) == 2
assert isinstance(m.get("platforms"), list),   f"platforms={m.get('platforms')}"
assert isinstance(m.get("metadata"), dict),    f"metadata={m.get('metadata')}"
assert m["metadata"].get("author") == "Tester"
assert m["metadata"].get("created") == "2026-01-01"
assert m["metadata"].get("last_reviewed") == "2026-01-01"
assert str(m["metadata"].get("review_interval_days")) == "90"
ok("top-level scalars, inline list, block list, nested objects")

# block scalar
m2 = v._parse_yaml_minimal("""
description: >-
  Line one of a long
  description spanning multiple lines.
license: MIT
""")
assert "Line one" in m2.get("description", ""), f"block scalar: {m2.get('description')}"
ok("block scalar (>-) parsed")

# ── Name regex ────────────────────────────────────────────────────────────────
print()
print("[GROUP] Name / naming rules")

assert v.NAME_RE.match("mitmproxy-traffic-capture")
assert v.NAME_RE.match("my-skill")
assert v.NAME_RE.match("a1")
assert not v.NAME_RE.match("BadName")
assert not v.NAME_RE.match("-starts-with-hyphen")
assert not v.NAME_RE.match("ends-with-hyphen-")
ok("NAME_RE valid / invalid patterns")

assert v.CONSEC_HYPHEN_RE.search("bad--name")
assert not v.CONSEC_HYPHEN_RE.search("good-name")
ok("CONSEC_HYPHEN_RE consecutive hyphens")

# ── Regex patterns ────────────────────────────────────────────────────────────
print()
print("[GROUP] Regex patterns")

assert v.SEMVER_RE.match("1.0.0")
assert v.SEMVER_RE.match("10.20.300")
assert not v.SEMVER_RE.match("1.0")
assert not v.SEMVER_RE.match("v1.0.0")
ok("SEMVER_RE valid / invalid")

assert v.DATE_RE.match("2026-04-14")
assert v.DATE_RE.match("2024-01-01")
assert not v.DATE_RE.match("14-04-2026")
assert not v.DATE_RE.match("2026/04/14")
assert not v.DATE_RE.match("2026-4-1")
ok("DATE_RE YYYY-MM-DD only")

assert v.ACTIVATION_RE.match("/mitmproxy-traffic-capture")
assert v.ACTIVATION_RE.match("/my-skill")
assert not v.ACTIVATION_RE.match("my-skill")           # missing slash
assert not v.ACTIVATION_RE.match("/My-Skill")          # uppercase
assert not v.ACTIVATION_RE.match("/skill name")        # space
ok("ACTIVATION_RE /skill-name format")

assert len("x" * 1025) > v.DESC_MAX_CHARS
ok(f"DESC_MAX_CHARS = {v.DESC_MAX_CHARS}")

# ── Frontmatter parser ────────────────────────────────────────────────────────
print()
print("[GROUP] Frontmatter parser")

skill_md = """---
name: mitmproxy-traffic-capture
license: MIT
activation: /mitmproxy-traffic-capture
metadata:
  author: AI-OS Contributors
  created: 2026-04-14
  last_reviewed: 2026-04-14
  review_interval_days: 90
---

# /mitmproxy-traffic-capture -- Test Skill

## Objective
Test objective here.

## Read Order
1. SKILL.md
"""

fm_text, body = v._parse_frontmatter(skill_md)
assert fm_text is not None
fm = v._parse_yaml_minimal(fm_text)
assert fm.get("license") == "MIT",                f"license={fm.get('license')}"
assert fm.get("activation") == "/mitmproxy-traffic-capture"
assert isinstance(fm.get("metadata"), dict),      f"metadata={fm.get('metadata')}"
assert fm["metadata"].get("author") == "AI-OS Contributors"
ok("frontmatter parsed: license, activation, metadata sub-fields")

assert body.lstrip().startswith("# /mitmproxy-traffic-capture")
ok("slash invocation header detected")

# No frontmatter case
fm_none, body_none = v._parse_frontmatter("# No frontmatter here")
assert fm_none is None
ok("missing frontmatter returns None correctly")

# ── Local link extractor ──────────────────────────────────────────────────────
print()
print("[GROUP] Local link extractor")

body_links = """
See [output schema](references/output-schema.md) for format.
[External link](https://example.com) not extracted.
[Safety rules](rules/safety.md#section-1) extracted without anchor.
[Anchor only](#heading) not extracted.
"""
links = v._extract_local_links(body_links)
assert "references/output-schema.md" in links,    f"missing output-schema: {links}"
assert "rules/safety.md" in links,                f"missing safety.md: {links}"
assert "https://example.com" not in links,        f"external in links: {links}"
assert "#heading" not in links,                   f"anchor in links: {links}"
ok(f"extracted {len(links)} local links, filtered externals and anchors")

# ── Integration: validate real skill ─────────────────────────────────────────
print()
print("[GROUP] Integration — mitmproxy-traffic-capture")

skill_path = Path(__file__).parent.parent / "skills" / "mitmproxy-traffic-capture"
result = v.validate_skill(skill_path)
assert result["valid"] is True,         f"skill invalid: errors={result['errors']}"
assert result["errors"] == [],          f"unexpected errors: {result['errors']}"
assert result["warnings"] == [],        f"unexpected warnings: {result['warnings']}"
ok("validate_skill() returns 0 errors, 0 warnings")

# ── Summary ───────────────────────────────────────────────────────────────────
print()
print(f"{'='*50}")
print(f"  Results: {passed} passed, {failed} failed")
if failed == 0:
    print("\n[OK] All unit tests passed")
else:
    print("\n[FAIL] Some tests failed")
    sys.exit(1)
