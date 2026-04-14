#!/usr/bin/env python3
"""
analyze.py — Universal Capture File Analyzer
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Reads JSON capture file (from capture_addon.py or cdp_capture.py)
and generates a full report: endpoint list, schemas, token info.

Usage:
  python analyze.py                          # analyze latest file
  python analyze.py capture_20260410.json    # analyze specific file
  python analyze.py --dir ./captures         # search in folder
  python analyze.py --format md              # markdown output (default)
  python analyze.py --format json            # JSON summary output
  python analyze.py --filter api.myapp.com   # show only this domain
"""

import json
import sys
import re
import base64
import argparse
import glob
from pathlib import Path
from datetime import datetime
from collections import defaultdict


# ══════════════════════════════════════════════════════════════
# LOAD
# ══════════════════════════════════════════════════════════════

def find_latest_capture(search_dir: Path = Path(".")) -> Path | None:
    patterns = ["capture_*.json", "cdp_capture_*.json",
                "mitm_capture_*.json", "all_capture_*.json"]
    files = []
    for p in patterns:
        files.extend(search_dir.glob(p))
    if not files: return None
    return max(files, key=lambda f: f.stat().st_mtime)


def load(path: str) -> tuple[dict, list]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    reqs = data.get("requests", data if isinstance(data, list) else [])
    meta = data.get("meta", {})
    return meta, reqs


# ══════════════════════════════════════════════════════════════
# TOKEN / JWT
# ══════════════════════════════════════════════════════════════

def decode_jwt(token: str) -> dict | None:
    try:
        parts = token.split(".")
        if len(parts) != 3: return None
        payload = parts[1] + "==" * 3
        return json.loads(base64.urlsafe_b64decode(payload))
    except Exception:
        return None


def extract_auth(req: dict) -> dict:
    headers = req.get("request", {}).get("headers", {})
    auth = headers.get("authorization") or headers.get("Authorization", "")
    result = {}
    if auth.startswith("Bearer "):
        token = auth[7:]
        result["type"] = "Bearer JWT"
        result["token_preview"] = token[:40] + "...[REDACTED]"
        claims = decode_jwt(token)
        if claims:
            result["claims"] = {k: v for k, v in claims.items()
                                if k in ("iss","aud","sub","email","scope","azp","exp","iat","tier")}
    elif auth:
        result["type"] = "Other"
        result["preview"] = auth[:30] + "..."
    return result


# ══════════════════════════════════════════════════════════════
# GROUPING & SCHEMA
# ══════════════════════════════════════════════════════════════

def group_by_endpoint(reqs: list, domain_filter: str = "") -> dict:
    groups = defaultdict(list)
    for r in reqs:
        url = r.get("url", "")
        if domain_filter and domain_filter not in url:
            continue
        m = re.match(r"https?://([^/]+)(.*?)(\?.*)?$", url)
        if not m: continue
        domain = m.group(1)
        path   = re.sub(r"/[0-9a-f]{8,}", "/{id}", m.group(2))  # normalize UUIDs
        path   = re.sub(r"/\d+", "/{n}", path)                   # normalize numeric IDs
        key    = f"{r.get('method','?')} {domain}{path}"
        groups[key].append(r)
    return dict(groups)


def infer_schema(body) -> dict | None:
    if not body or not isinstance(body, dict): return None
    def t(v):
        if isinstance(v, dict):  return {k: t(vv) for k, vv in v.items()}
        if isinstance(v, list):  return [t(v[0])] if v else []
        if isinstance(v, bool):  return "boolean"
        if isinstance(v, int):   return "integer"
        if isinstance(v, float): return "float"
        if isinstance(v, str):
            if len(v) > 100: return f"string(len={len(v)})"
            return f'"{v}"'
        return type(v).__name__
    return t(body)


# ══════════════════════════════════════════════════════════════
# MARKDOWN REPORT
# ══════════════════════════════════════════════════════════════

def endpoint_doc(key: str, entries: list) -> str:
    method, url = key.split(" ", 1)
    s   = entries[0]
    out = [f"## `{method} /{url.split('/',3)[-1] if '/' in url else url}`\n"]
    out.append(f"- **Full URL:** `{url}`")
    out.append(f"- **Calls:** {len(entries)}")

    auth = extract_auth(s)
    if auth:
        out.append(f"- **Auth:** {auth.get('type','?')}")
        if "claims" in auth:
            for k, v in auth["claims"].items():
                out.append(f"  - `{k}`: `{v}`")

    # Request body
    req_body = s.get("request", {}).get("body")
    if req_body:
        out.append("\n### Request Body\n```json")
        out.append(json.dumps(req_body, indent=2, ensure_ascii=False)[:3000])
        out.append("```")
        schema = infer_schema(req_body)
        if schema:
            out.append("\n**Schema:**\n```json")
            out.append(json.dumps(schema, indent=2, ensure_ascii=False))
            out.append("```")

    # Response
    resp = s.get("response", {})
    out.append(f"\n### Response `{resp.get('status','?')}`")
    resp_body = resp.get("body")
    if resp_body:
        out.append("```json")
        body_str = json.dumps(resp_body, indent=2, ensure_ascii=False) if isinstance(resp_body, (dict,list)) else str(resp_body)
        out.append(body_str[:3000])
        out.append("```")

    return "\n".join(out)


def make_markdown(meta: dict, reqs: list, groups: dict, capture_file: str) -> str:
    lines = [
        f"# Traffic Capture Analysis",
        f"\n*File: `{capture_file}`*  ",
        f"*Captured: {meta.get('captured_at', meta.get('start_time','?'))}*  ",
        f"*Total requests: {len(reqs)}*\n",
        "---\n",
        "## Summary\n",
    ]

    # Domain breakdown
    by_domain = defaultdict(list)
    by_status = defaultdict(int)
    by_method = defaultdict(int)
    for r in reqs:
        m = re.match(r"https?://([^/]+)", r.get("url",""))
        if m: by_domain[m.group(1)].append(r)
        by_method[r.get("method","?")] += 1
        by_status[r.get("response",{}).get("status","?")] += 1

    lines.append("| Domain | Requests | Methods |")
    lines.append("|--------|----------|---------|")
    for d, rs in sorted(by_domain.items(), key=lambda x: -len(x[1])):
        methods = ", ".join(sorted(set(r["method"] for r in rs)))
        lines.append(f"| `{d}` | {len(rs)} | {methods} |")

    lines.append(f"\n**HTTP Methods:** {dict(sorted(by_method.items()))}")
    lines.append(f"\n**Status Codes:** {dict(sorted(by_status.items()))}")

    # Error list
    errors = [r for r in reqs if r.get("response",{}).get("status",0) >= 400]
    if errors:
        lines.append(f"\n### Errors ({len(errors)})\n")
        for e in errors:
            lines.append(f"- `[{e['method']}] {e['response']['status']}` {e['url']}")

    # Endpoint list
    lines.append("\n---\n\n## Endpoints\n")
    for k, v in sorted(groups.items()):
        lines.append(f"- `{k}` × {len(v)}")

    # Endpoint details
    lines.append("\n---\n\n# Endpoint Details\n")
    for key, entries in sorted(groups.items()):
        lines.append("\n---\n")
        lines.append(endpoint_doc(key, entries))

    return "\n".join(lines)


# ══════════════════════════════════════════════════════════════
# TERMINAL SUMMARY
# ══════════════════════════════════════════════════════════════

def print_summary(meta: dict, reqs: list, groups: dict):
    by_domain = defaultdict(int)
    for r in reqs:
        m = re.match(r"https?://([^/]+)", r.get("url",""))
        if m: by_domain[m.group(1)] += 1

    errors = [r for r in reqs if r.get("response",{}).get("status",0) >= 400]
    posts  = [r for r in reqs if r.get("method") == "POST"]

    print(f"\n{'━'*65}")
    print(f"  CAPTURE SUMMARY")
    print(f"{'━'*65}")
    print(f"  Total requests : {len(reqs)}")
    print(f"  Endpoints      : {len(groups)}")
    print(f"  Domains        : {len(by_domain)}")
    print(f"  POST requests  : {len(posts)}")
    print(f"  Errors (4xx+)  : {len(errors)}")
    print(f"\n  DOMAINS:")
    for d, n in sorted(by_domain.items(), key=lambda x: -x[1]):
        print(f"    {n:4d}  {d}")
    if errors:
        print(f"\n  ERRORS:")
        for e in errors:
            print(f"    [{e['method']}] {e['response']['status']} {e['url'][:70]}")
    print(f"{'━'*65}\n")


# ══════════════════════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════════════════════

def main():
    parser = argparse.ArgumentParser(description="Universal Capture Analyzer")
    parser.add_argument("file",    nargs="?", help="Capture JSON file")
    parser.add_argument("--dir",   default=".", help="Search directory")
    parser.add_argument("--format",choices=["md","json","terminal"], default="md")
    parser.add_argument("--filter",default="", help="Filter by domain")
    args = parser.parse_args()

    # Locate file
    if args.file:
        capture_path = Path(args.file)
    else:
        capture_path = find_latest_capture(Path(args.dir))
        if not capture_path:
            # Try captures/ subfolder
            capture_path = find_latest_capture(Path(args.dir) / "captures")
        if not capture_path:
            print("No capture file found. Pass path directly: python analyze.py <file.json>")
            sys.exit(1)

    print(f"Reading: {capture_path}")
    meta, reqs = load(str(capture_path))
    groups = group_by_endpoint(reqs, args.filter)
    print(f"{len(reqs)} requests | {len(groups)} unique endpoints")

    if args.format == "terminal":
        print_summary(meta, reqs, groups)
        return

    if args.format == "md":
        report = make_markdown(meta, reqs, groups, capture_path.name)
        out = capture_path.with_suffix("").with_name(capture_path.stem + "_analysis.md")
        out.write_text(report, encoding="utf-8")
        print_summary(meta, reqs, groups)
        print(f"Markdown docs → {out}")

    elif args.format == "json":
        summary = {
            "file": str(capture_path),
            "total_requests": len(reqs),
            "endpoints": {k: len(v) for k, v in groups.items()},
            "domains": list(set(re.match(r"https?://([^/]+)",r.get("url","")).group(1)
                               for r in reqs if re.match(r"https?://([^/]+)", r.get("url","")))),
            "errors": [{"method":r["method"],"status":r["response"]["status"],"url":r["url"]}
                       for r in reqs if r.get("response",{}).get("status",0) >= 400],
        }
        out = capture_path.with_suffix("").with_name(capture_path.stem + "_summary.json")
        out.write_text(json.dumps(summary, indent=2, ensure_ascii=False))
        print(f"JSON summary → {out}")


if __name__ == "__main__":
    main()
