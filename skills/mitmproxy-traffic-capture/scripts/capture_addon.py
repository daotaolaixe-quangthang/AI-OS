#!/usr/bin/env python3
"""
capture_addon.py — Universal mitmproxy Proxy Addon
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Usage: mitmdump -s capture_addon.py --listen-port 8080 --ssl-insecure

Edit the CONFIGURE section below for your project.
Output: capture_YYYYMMDD_HHMMSS.json in the same folder as this script.
"""

import gzip
import json
import zlib
from datetime import datetime
from pathlib import Path
from mitmproxy import ctx, http

# ══════════════════════════════════════════════════════════════
# CONFIGURE — edit per project
# ══════════════════════════════════════════════════════════════

# ["*"] = capture ALL domains. Or specify: ["api.yourapp.com", "cdn.yourapp.com"]
TARGET_DOMAINS: list[str] = ["*"]

# Domains to always skip (static assets, analytics, fonts...)
SKIP_DOMAINS: list[str] = [
    "fonts.googleapis.com", "fonts.gstatic.com",
    "www.gstatic.com", "ssl.gstatic.com",
    "safebrowsing.googleapis.com",
    "analytics.google.com", "www.google-analytics.com",
    "doubleclick.net", "googletagmanager.com",
]

# Static file extensions to skip
SKIP_EXTENSIONS: tuple = (".js", ".css", ".png", ".ico", ".woff2",
                           ".svg", ".map", ".gif", ".jpg", ".jpeg",
                           ".webp", ".ttf", ".eot", ".otf")

# Truncate bodies larger than N characters (keeps memory small)
MAX_BODY_CHARS: int = 8_000

# Output directory — created at the CWD where mitmdump is launched.
#   → Run from your project root → captures/ appears at your project root.
#   → Override: set env var MITM_CAPTURE_DIR=C:\MyProject\captures
import os as _os
OUTPUT_DIR = Path(
    _os.environ.get("MITM_CAPTURE_DIR", "")
    or Path.cwd() / "captures"
)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# ══════════════════════════════════════════════════════════════
# STATE
# ══════════════════════════════════════════════════════════════

entries: list = []
counter: int = 0
start_time = datetime.now().isoformat()
CAPTURE_ALL = ("*" in TARGET_DOMAINS)

print(f"[UniversalCapture] Output → {OUTPUT_DIR}")


# ══════════════════════════════════════════════════════════════
# HELPERS
# ══════════════════════════════════════════════════════════════

def should_capture(url: str) -> bool:
    if any(url.lower().endswith(ext) for ext in SKIP_EXTENSIONS):
        return False
    if any(d in url for d in SKIP_DOMAINS):
        return False
    if CAPTURE_ALL:
        return True
    return any(d in url for d in TARGET_DOMAINS)


def _try_decompress(raw: bytes) -> bytes:
    """Try gzip / deflate / zlib decompression. Return raw bytes on failure."""
    # gzip
    try:
        return gzip.decompress(raw)
    except Exception:
        pass
    # deflate (zlib with header)
    try:
        return zlib.decompress(raw)
    except Exception:
        pass
    # deflate (raw, no header)
    try:
        return zlib.decompress(raw, -15)
    except Exception:
        pass
    return raw


def safe_body(raw: bytes, ct: str = "", encoding: str = "") -> object:
    """Decode response/request body safely, parse JSON if possible.

    Accepts raw_content (never raises ValueError unlike .content).
    Attempts manual decompression when encoding hints are present.
    """
    if not raw:
        return None

    # Decompress if Content-Encoding suggests it
    enc = encoding.lower()
    if enc in ("gzip", "deflate", "br"):
        raw = _try_decompress(raw)
    elif not enc and raw[:2] == b"\x1f\x8b":  # gzip magic bytes
        raw = _try_decompress(raw)

    try:
        text = raw.decode("utf-8", errors="replace")
    except Exception:
        return f"[binary {len(raw):,} bytes]"

    if "multipart" in ct:
        return f"[multipart/form-data {len(raw):,} bytes]"

    # Try JSON parse
    is_json = "json" in ct or text.strip().startswith(("{", "["))
    if is_json:
        try:
            parsed = json.loads(text)
            # Truncate large base64 blobs
            if isinstance(parsed, dict):
                for key in list(parsed.keys()):
                    val = parsed.get(key)
                    if isinstance(val, str) and len(val) > 10_000:
                        parsed[key] = f"[base64/large string truncated — {len(val):,} chars]"
            return parsed
        except Exception:
            pass

    # Truncate long strings
    if len(text) > MAX_BODY_CHARS:
        return f"[truncated {len(text):,} chars] {text[:500]}..."
    return text


def color_log(counter: int, method: str, status: int, url: str, source: str = ""):
    ok    = status < 300
    color = "\033[92m" if ok else ("\033[93m" if status < 500 else "\033[91m")
    reset = "\033[0m"
    src   = f" [{source}]" if source else ""
    short = url.replace("https://", "").replace("http://", "")[:90]
    print(f"{color}#{counter:03d}{src} {method} {status}{reset} {short}")


# ══════════════════════════════════════════════════════════════
# MITMPROXY ADDON
# ══════════════════════════════════════════════════════════════

class UniversalCapture:

    def response(self, flow: http.HTTPFlow):
        global counter
        url = flow.request.pretty_url
        if not should_capture(url):
            return

        counter += 1
        req_ct  = flow.request.headers.get("content-type", "")
        resp_ct = flow.response.headers.get("content-type", "")

        # Detect traffic source: Python client vs Browser
        ua = flow.request.headers.get("user-agent", "").lower()
        if "python" in ua or not ua:
            source = "PYTHON"
        elif "mozilla" in ua:
            source = "BROWSER"
        else:
            source = "OTHER"

        entry = {
            "id":        counter,
            "timestamp": datetime.now().isoformat(),
            "source":    source,
            "method":    flow.request.method,
            "url":       url,
            "request": {
                "headers": dict(flow.request.headers),
                "body":    safe_body(
                    flow.request.raw_content or b"",
                    req_ct,
                    flow.request.headers.get("content-encoding", ""),
                ),
            },
            "response": {
                "status":  flow.response.status_code,
                "headers": dict(flow.response.headers),
                "body":    safe_body(
                    flow.response.raw_content or b"",
                    resp_ct,
                    flow.response.headers.get("content-encoding", ""),
                ),
            },
        }
        entries.append(entry)
        color_log(counter, flow.request.method, flow.response.status_code, url, source)

    def done(self):
        if not entries:
            ctx.log.info("[UniversalCapture] No requests captured.")
            return

        ts   = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = OUTPUT_DIR / f"capture_{ts}.json"

        py_count  = sum(1 for e in entries if e["source"] == "PYTHON")
        br_count  = sum(1 for e in entries if e["source"] == "BROWSER")
        domains   = sorted(set(
            e["url"].split("/")[2] for e in entries if "/" in e["url"]
        ))

        payload = {
            "meta": {
                "tool":             "UniversalCapture v2.0",
                "captured_at":      start_time,
                "finished_at":      datetime.now().isoformat(),
                "total_requests":   len(entries),
                "python_requests":  py_count,
                "browser_requests": br_count,
                "domains_captured": domains,
                "target_domains":   TARGET_DOMAINS,
                "capture_all":      CAPTURE_ALL,
            },
            "requests": entries,
        }

        path.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False),
            encoding="utf-8"
        )

        print(f"\n{'='*65}")
        print(f"  Saved {len(entries)} requests → {path.name}")
        print(f"     Python requests:  {py_count}")
        print(f"     Browser requests: {br_count}")
        print(f"     Domains: {', '.join(domains[:5])}{'...' if len(domains)>5 else ''}")
        print(f"{'='*65}")


addons = [UniversalCapture()]
