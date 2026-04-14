#!/usr/bin/env python3
"""
run-evals.py  v1.1 -- AI-OS Skill Eval Runner
==============================================
Reads skills/<name>/evals/evals.json and prints a pass/fail table for
each test case (id, name, should_trigger, prompt).

NOTE: This runner is a *documentation* / *dry-run* evaluator.
      It prints the test cases and their expected outcomes -- no live
      agent calls are made.  For live invocation testing, wire up the
      agent-callable hook in evals/runner.py (future task).

Usage:
    python tooling/run-evals.py skills/<name>          # single skill
    python tooling/run-evals.py skills/<name> --json
    python tooling/run-evals.py skills/                # all skills (multi)
    python tooling/run-evals.py skills/ --skill-name <name>  # filtered

Exit codes:
    0  All skills have test cases and at least 1 near-miss negative
    1  Error OR any skill has 0 test cases / 0 near-miss negatives

Zero external dependencies -- pure Python stdlib only.
Windows cp1252-safe: all output goes through _print().
"""

import json
import sys
from pathlib import Path

# ── Repo layout ───────────────────────────────────────────────────────────────
REPO_ROOT  = Path(__file__).parent.parent
SKILLS_DIR = REPO_ROOT / "skills"


# ── Safe print (Windows cp1252 safe) ─────────────────────────────────────────
def _print(msg: str) -> None:
    safe = msg.encode("ascii", errors="replace").decode("ascii")
    print(safe)


# ══════════════════════════════════════════════════════════════════════════════
# Core logic
# ══════════════════════════════════════════════════════════════════════════════

def _load_evals(skill_dir: Path) -> tuple[dict, str | None]:
    """
    Load evals.json from skill_dir/evals/evals.json.

    Returns:
        (data_dict, error_message)  -- error_message is None on success.
    """
    evals_path = skill_dir / "evals" / "evals.json"

    if not skill_dir.exists():
        return {}, f"Skill directory not found: {skill_dir}"

    if not (skill_dir / "evals").is_dir():
        return {}, f"Missing evals/ directory in: {skill_dir}"

    if not evals_path.exists():
        return {}, f"Missing evals/evals.json in: {skill_dir}"

    try:
        raw = evals_path.read_text(encoding="utf-8")
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        return {}, f"evals.json is not valid JSON: {exc}"
    except Exception as exc:
        return {}, f"Could not read evals.json: {exc}"

    return data, None


def _col(text: str, width: int, pad: str = " ") -> str:
    """Left-pad text into a fixed-width column, truncating with ... if too long."""
    text = str(text)
    if len(text) > width:
        text = text[: width - 3] + "..."
    return text.ljust(width, pad)


def run_evals_human(skill_dir: Path) -> int:
    """
    Print a human-readable pass/fail table for all evals in the skill.

    Returns exit code: 0 = success, 1 = error.
    """
    data, err = _load_evals(skill_dir)
    if err:
        _print(f"[ERROR] {err}")
        return 1

    skill_name   = data.get("skill_name", skill_dir.name)
    version      = data.get("version", "?")
    evals_list   = data.get("evals", [])

    if not evals_list:
        _print(f"[WARN]  evals.json for '{skill_name}' has no test cases.")
        _print("        Add at least 1 trigger + 1 near-miss negative case.")
        return 1  # consistent with multi-skill exit contract

    # ── Header ──────────────────────────────────────────────────────────────
    _print(f"\n[EVALS] {skill_name}  v{version}")
    _print(f"        {len(evals_list)} test case(s)\n")

    # ── Column widths ────────────────────────────────────────────────────────
    W_ID      =  4
    W_TRIGGER =  9   # "EXPECTED"
    W_NAME    = 24
    W_PROMPT  = 55

    sep = "-" * (W_ID + 1 + W_TRIGGER + 1 + W_NAME + 1 + W_PROMPT + 1)

    header = (
        _col("ID",       W_ID)      + " " +
        _col("EXPECTED", W_TRIGGER) + " " +
        _col("NAME",     W_NAME)    + " " +
        _col("PROMPT",   W_PROMPT)
    )
    _print(header)
    _print(sep)

    # ── Rows ─────────────────────────────────────────────────────────────────
    pass_count = 0
    fail_count = 0   # reserved for future live-runner results

    for ev in evals_list:
        ev_id      = ev.get("id", "?")
        ev_name    = ev.get("name", "")
        ev_trigger = ev.get("should_trigger", True)
        ev_prompt  = ev.get("prompt", "")

        trigger_label = "TRIGGER" if ev_trigger else "NO-TRIG"

        row = (
            _col(str(ev_id),      W_ID)      + " " +
            _col(trigger_label,   W_TRIGGER) + " " +
            _col(ev_name,         W_NAME)    + " " +
            _col(ev_prompt,       W_PROMPT)
        )
        _print(row)
        pass_count += 1

    _print(sep)
    _print(f"\n  {pass_count} test case(s) loaded.")

    # Summary of expected outcomes
    n_trigger    = sum(1 for e in evals_list if e.get("should_trigger", True))
    n_no_trigger = sum(1 for e in evals_list if not e.get("should_trigger", True))
    _print(f"  Should trigger   : {n_trigger}")
    _print(f"  Should NOT trigger: {n_no_trigger}")

    if n_no_trigger == 0:
        _print("\n  [WARN] No near-miss negative test (should_trigger: false).")
        _print("         Add one to prevent skill over-invocation.")

    _print("")
    return 0


def run_evals_json(skill_dir: Path) -> int:
    """
    Print JSON summary of evals and return exit code.
    """
    data, err = _load_evals(skill_dir)
    if err:
        print(json.dumps({"ok": False, "error": err}, indent=2))
        return 1

    skill_name = data.get("skill_name", skill_dir.name)
    version    = data.get("version", "?")
    evals_list = data.get("evals", [])

    n_trigger    = sum(1 for e in evals_list if e.get("should_trigger", True))
    n_no_trigger = sum(1 for e in evals_list if not e.get("should_trigger", True))

    output = {
        "ok":          True,
        "skill_name":  skill_name,
        "version":     version,
        "total":       len(evals_list),
        "trigger":     n_trigger,
        "no_trigger":  n_no_trigger,
        "has_negative": n_no_trigger > 0,
        "evals":       evals_list,
    }
    print(json.dumps(output, indent=2, ensure_ascii=False))
    return 0


# ====================================================================
# Multi-skill support
# ====================================================================

def _discover_skill_dirs(base: Path, skill_name_filter: str = "") -> list[Path]:
    """
    Return sorted list of skill directories under base.
    A directory qualifies if it is a real skill (has manifest.yaml)
    OR has an evals/ subdirectory (allows eval-only dirs).
    If base itself has manifest.yaml, treat it as a single skill.
    """
    # Single skill shortcut
    if (base / "manifest.yaml").exists():
        return [base]

    candidates = sorted([
        d for d in base.iterdir()
        if d.is_dir()
        and not d.name.startswith(".")
        # Only include real skills or dirs that at least have evals/
        and (
            (d / "manifest.yaml").exists()
            or (d / "evals" / "evals.json").exists()
        )
    ])

    if skill_name_filter:
        candidates = [d for d in candidates if skill_name_filter.lower() in d.name.lower()]

    return candidates


def _eval_summary_row(skill_dir: Path) -> dict:
    """
    Load evals for one skill and return a summary dict:
      skill, total, trigger, no_trigger, has_negative, error
    """
    data, err = _load_evals(skill_dir)
    if err:
        return {
            "skill":       skill_dir.name,
            "total":       0,
            "trigger":     0,
            "no_trigger":  0,
            "has_negative": False,
            "error":       err,
        }
    evals_list   = data.get("evals", [])
    n_trigger    = sum(1 for e in evals_list if e.get("should_trigger", True))
    n_no_trigger = sum(1 for e in evals_list if not e.get("should_trigger", True))
    return {
        "skill":       skill_dir.name,
        "total":       len(evals_list),
        "trigger":     n_trigger,
        "no_trigger":  n_no_trigger,
        "has_negative": n_no_trigger > 0,
        "error":       None,
    }


def run_evals_all(base: Path, skill_name_filter: str = "", as_json: bool = False) -> int:
    """
    Multi-skill mode: run evals against every skill under base.

    Returns:
        0  all skills have test cases AND at least 1 near-miss negative
        1  any skill has 0 test cases OR 0 near-miss negatives (or error)
    """
    dirs = _discover_skill_dirs(base, skill_name_filter)
    if not dirs:
        _print(f"[ERROR] No skill directories found under: {base}")
        return 1

    rows = [_eval_summary_row(d) for d in dirs]

    if as_json:
        summary = {
            "base":   str(base),
            "total_skills": len(rows),
            "skills_missing_cases":    sum(1 for r in rows if r["total"] == 0),
            "skills_missing_negative": sum(1 for r in rows if not r["has_negative"]),
            "skills": rows,
        }
        print(json.dumps(summary, indent=2, ensure_ascii=False))
    else:
        # ── Header ──────────────────────────────────────────────────────
        W_SKILL = 38
        W_TOT   =  7
        W_TRIG  =  9
        W_NOTRIG= 10
        W_NEG   = 13

        sep = "-" * (W_SKILL + W_TOT + W_TRIG + W_NOTRIG + W_NEG + 5)
        hdr = (
            _col("SKILL",        W_SKILL) + " " +
            _col("TOTAL",        W_TOT)   + " " +
            _col("TRIGGER",      W_TRIG)  + " " +
            _col("NO-TRIGGER",   W_NOTRIG)+ " " +
            _col("HAS-NEGATIVE", W_NEG)
        )
        _print(f"\n[EVALS SUMMARY]  (base: {base.name}/)\n")
        _print(hdr)
        _print(sep)

        for r in rows:
            neg_flag = "YES" if r["has_negative"] else "NO  <-- WARN"
            err_note = f"  [ERROR: {r['error'][:40]}]" if r["error"] else ""
            row = (
                _col(r["skill"],       W_SKILL) + " " +
                _col(str(r["total"]),  W_TOT)   + " " +
                _col(str(r["trigger"]),W_TRIG)  + " " +
                _col(str(r["no_trigger"]), W_NOTRIG) + " " +
                _col(neg_flag,         W_NEG)   + err_note
            )
            _print(row)

        _print(sep)
        n_skills  = len(rows)
        n_ok      = sum(1 for r in rows if r["total"] > 0 and r["has_negative"])
        n_no_case = sum(1 for r in rows if r["total"] == 0)
        n_no_neg  = sum(1 for r in rows if r["total"] > 0 and not r["has_negative"])
        _print(f"\n  Skills checked    : {n_skills}")
        _print(f"  Fully covered     : {n_ok}")
        if n_no_case:
            _print(f"  No test cases     : {n_no_case}  [WARN]")
        if n_no_neg:
            _print(f"  Missing negative  : {n_no_neg}  [WARN]")
        _print("")

    # ── Exit code ────────────────────────────────────────────────────
    any_bad = any(r["total"] == 0 or not r["has_negative"] for r in rows)
    return 1 if any_bad else 0


# ====================================================================
# CLI entry point
# ====================================================================

def main() -> None:
    if len(sys.argv) < 2:
        _print(
            "Usage:\n"
            "  python tooling/run-evals.py skills/<name>\n"
            "  python tooling/run-evals.py skills/<name> --json\n"
            "  python tooling/run-evals.py skills/              (all skills)\n"
            "  python tooling/run-evals.py skills/ --skill-name <filter>\n"
            "\nExit codes: 0 = success  |  1 = error or coverage gap"
        )
        sys.exit(1)

    target   = Path(sys.argv[1])
    use_json = "--json" in sys.argv

    # --skill-name filter (only meaningful in directory mode)
    skill_filter = ""
    if "--skill-name" in sys.argv:
        idx = sys.argv.index("--skill-name")
        if idx + 1 < len(sys.argv):
            skill_filter = sys.argv[idx + 1]

    # Resolve relative path against repo root
    if not target.is_absolute():
        target = REPO_ROOT / target

    if not target.exists():
        _print(f"[ERROR] Path not found: {target}")
        sys.exit(1)

    # ── Determine mode ────────────────────────────────────────────────
    # Multi-skill mode: target is a directory that is NOT itself a skill
    # (i.e. it doesn't have its own manifest.yaml — it's the skills/ root)
    is_multi = target.is_dir() and not (target / "manifest.yaml").exists()

    if is_multi:
        code = run_evals_all(target, skill_name_filter=skill_filter, as_json=use_json)
    elif use_json:
        code = run_evals_json(target)
    else:
        code = run_evals_human(target)

    sys.exit(code)


if __name__ == "__main__":
    main()
