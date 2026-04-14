#!/usr/bin/env python3
"""
read_capture.py — Quick Terminal Reader for Capture Files
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Print request/response from a capture JSON file to terminal.

Usage:
  python read_capture.py                           # Read latest file, show index
  python read_capture.py capture.json              # Read specific file
  python read_capture.py capture.json --id 3       # Show request #3
  python read_capture.py capture.json --url login  # Filter by URL keyword
  python read_capture.py capture.json --method POST # POST only
  python read_capture.py capture.json --errors     # 4xx/5xx only
  python read_capture.py capture.json --index      # Index only (no body)
"""

import json
import sys
import re
import glob
import argparse
from pathlib import Path


# ── Colors ──────────────────────────────────────────────────
C_GREEN  = "\033[92m"; C_RED  = "\033[91m"; C_YELLOW = "\033[93m"
C_CYAN   = "\033[96m"; C_GRAY = "\033[90m"; C_BOLD   = "\033[1m"
C_RESET  = "\033[0m"

def c(text, color): return f"{color}{text}{C_RESET}"


def find_latest(search_dirs=(".", "captures")) -> Path | None:
    patterns = ["capture_*.json", "cdp_capture_*.json",
                "mitm_capture_*.json", "all_capture_*.json"]
    found = []
    for d in search_dirs:
        for p in patterns:
            found.extend(Path(d).glob(p))
    return max(found, key=lambda f: f.stat().st_mtime) if found else None


def load(path: str) -> list:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return data.get("requests", data if isinstance(data, list) else [])


def status_color(s):
    if isinstance(s, int):
        if s < 300: return C_GREEN
        if s < 400: return C_YELLOW
        return C_RED
    return C_GRAY


def print_index(reqs: list):
    print(f"\n{c('INDEX', C_BOLD)} — {len(reqs)} requests\n")
    print(f"{'#':>4}  {'METHOD':<8} {'STATUS':>7}  {'SOURCE':<10}  URL")
    print("─" * 85)
    for r in reqs:
        idx    = r.get("id", "?")
        method = r.get("method", "?")
        url    = r.get("url", "")[:70]
        resp   = r.get("response") or {}
        status = resp.get("status", "?") if resp else "?"
        src    = r.get("source", r.get("type", ""))[:9]
        sc     = status_color(status)
        print(f"{str(idx):>4}  {method:<8}  {c(str(status), sc):>13}  {c(src, C_GRAY):<10}  {url}")
    print()


def print_request(r: dict, verbose: bool = True):
    method = r.get("method", "?")
    url    = r.get("url", "")
    resp   = r.get("response") or {}
    status = resp.get("status", "?")
    src    = r.get("source", "")
    sc     = status_color(status)

    req_id = r.get("id", "?")
    print(f"\n{'=' * 70}")
    print(f"  {c(f'#{req_id:03}' if isinstance(req_id, int) else f'#{req_id}', C_CYAN)}  "
          f"{c(method, C_BOLD)}  {c(str(status), sc)}  "
          f"{c(src, C_GRAY)}")
    print(f"  URL: {url}")

    if not verbose:
        return

    # Request headers (abbreviated)
    req_hdrs = (r.get("request") or {}).get("headers", {})
    if req_hdrs:
        auth = req_hdrs.get("authorization") or req_hdrs.get("Authorization", "")
        ct   = req_hdrs.get("content-type") or req_hdrs.get("Content-Type", "")
        if auth:
            display = auth[:30] + "...[REDACTED]" if len(auth) > 30 else auth
            print(f"  Auth: {c(display, C_YELLOW)}")
        if ct:
            print(f"  Content-Type: {ct}")

    # Request body
    req_body = (r.get("request") or {}).get("body")
    if req_body:
        print(f"\n{c('  ── REQUEST BODY ──', C_CYAN)}")
        if isinstance(req_body, (dict, list)):
            print(json.dumps(req_body, indent=2, ensure_ascii=False)[:3000])
        else:
            print(str(req_body)[:1000])

    # Response body
    resp_body = resp.get("body")
    if resp_body:
        is_ok = isinstance(status, int) and status < 300
        print(f"\n{c('  ── RESPONSE BODY ──', C_GREEN if is_ok else C_RED)}")
        if isinstance(resp_body, (dict, list)):
            print(json.dumps(resp_body, indent=2, ensure_ascii=False)[:3000])
        else:
            print(str(resp_body)[:1000])
    print()


def main():
    parser = argparse.ArgumentParser(description="Quick capture file reader")
    parser.add_argument("file",     nargs="?",   help="Capture JSON file")
    parser.add_argument("--id",     type=int,    help="Show request by ID")
    parser.add_argument("--url",    type=str,    help="Filter by URL keyword")
    parser.add_argument("--method", type=str,    help="Filter by HTTP method")
    parser.add_argument("--errors", action="store_true", help="Show 4xx/5xx only")
    parser.add_argument("--index",  action="store_true", help="Show index only")
    parser.add_argument("--n",      type=int, default=None, help="Show last N requests")
    args = parser.parse_args()

    # Find capture file
    if args.file:
        path = args.file
    else:
        found = find_latest()
        if not found:
            print("No capture file found.")
            return
        path = str(found)
        print(f"Auto-selected: {path}")

    reqs = load(path)
    if not reqs:
        print("Capture file is empty or invalid.")
        return

    # Apply filters
    filtered = reqs
    if args.method:
        filtered = [r for r in filtered if r.get("method", "").upper() == args.method.upper()]
    if args.url:
        filtered = [r for r in filtered if args.url.lower() in r.get("url", "").lower()]
    if args.errors:
        filtered = [r for r in filtered if (r.get("response") or {}).get("status", 0) >= 400]
    if args.n:
        filtered = filtered[-args.n:]

    # Display
    if args.id:
        match = next((r for r in reqs if r.get("id") == args.id), None)
        if match:
            print_request(match)
        else:
            print(f"ID #{args.id} not found")
    elif args.index or not (args.url or args.method or args.errors or args.n):
        print_index(filtered)
        if not args.index:
            print(f"Use --id N to see details for request #N")
            print(f"Example: python read_capture.py {Path(path).name} --id 1")
    else:
        print(f"\nFilter results: {len(filtered)}/{len(reqs)} requests")
        for r in filtered:
            print_request(r)


if __name__ == "__main__":
    main()
