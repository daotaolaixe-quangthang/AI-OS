#!/usr/bin/env python3
"""
cdp_capture.py — Universal CDP Browser Traffic Capture
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Uses Chrome DevTools Protocol to capture browser traffic.
No CA certificate required. OAuth/Google login works normally.

Usage:
  python cdp_capture.py                              # Open Chrome + capture
  python cdp_capture.py --url https://myapp.com      # Open specific URL
  python cdp_capture.py --all                        # Capture all domains
  python cdp_capture.py --domains api.x.com cdn.x.com
  python cdp_capture.py --cdp-url http://localhost:9222 --all  # Connect to running browser

Requires: pip install playwright && python -m playwright install chromium
Output:   cdp_capture_YYYYMMDD_HHMMSS.json
"""

import asyncio
import json
import os
import sys
import argparse
import subprocess
from datetime import datetime
from pathlib import Path

# Fix Unicode output on Windows terminals (cp1252 → utf-8)
if sys.stdout.encoding and sys.stdout.encoding.lower() not in ('utf-8', 'utf8'):
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass

# ── Auto-install playwright if not present ──────────────────────
try:
    from playwright.async_api import async_playwright
except ImportError:
    print("Installing playwright...")
    subprocess.run([sys.executable, "-m", "pip", "install", "playwright"], check=True)
    subprocess.run([sys.executable, "-m", "playwright", "install", "chromium"], check=True)
    from playwright.async_api import async_playwright

# ══════════════════════════════════════════════════════════════
# CONFIGURE — edit per project
# ══════════════════════════════════════════════════════════════

DEFAULT_START_URL = "about:blank"    # URL to open on launch. Replace with your app URL.

DEFAULT_TARGET_DOMAINS = [           # [] = capture ALL domains
    # "api.yourapp.com",
    # "cdn.yourapp.com",
]

DEFAULT_SKIP_DOMAINS = [
    "fonts.googleapis.com", "fonts.gstatic.com",
    "www.gstatic.com", "ssl.gstatic.com",
    "safebrowsing.googleapis.com",
    "update.googleapis.com",
    "play.google.com",
]

SKIP_EXTENSIONS = (".js", ".css", ".png", ".ico", ".woff2",
                   ".svg", ".map", ".gif", ".jpg", ".jpeg", ".webp")

# Output: prefer project_root/captures/, fallback to script directory
_script_dir       = Path(__file__).parent
_project_captures = _script_dir.parent.parent.parent.parent / "captures"
OUTPUT_DIR        = _project_captures if _project_captures.parent.exists() else _script_dir
PROFILE_DIR       = _script_dir / "chrome_profile"  # Persistent Google session

# ══════════════════════════════════════════════════════════════
# CAPTURE ENGINE
# ══════════════════════════════════════════════════════════════

class CDPCaptureEngine:
    def __init__(self, target_domains: list, skip_domains: list, capture_all: bool):
        self.target_domains = target_domains
        self.skip_domains   = skip_domains
        self.capture_all    = capture_all or not target_domains
        self.entries: list  = []
        self._pending: dict = {}
        self._lock          = asyncio.Lock()
        self._counter       = 0
        self.start_time     = datetime.now().isoformat()

    def should_capture(self, url: str) -> bool:
        if any(url.lower().endswith(e) for e in SKIP_EXTENSIONS): return False
        if any(d in url for d in self.skip_domains): return False
        if self.capture_all: return True
        return any(d in url for d in self.target_domains)

    def _parse(self, raw):
        if not raw: return None
        if isinstance(raw, (dict, list)): return raw
        if isinstance(raw, bytes): raw = raw.decode("utf-8", errors="replace")
        if isinstance(raw, str):
            raw = raw.strip()
            if not raw: return None
            try: return json.loads(raw)
            except Exception:
                return f"[truncated {len(raw)} chars] {raw[:300]}..." if len(raw) > 60_000 else raw
        return str(raw)

    def on_request(self, event: dict):
        url = event.get("request", {}).get("url", "")
        if not self.should_capture(url): return
        req = event.get("request", {})
        self._pending[event["requestId"]] = {
            "id": None, "timestamp": datetime.now().isoformat(),
            "method": req.get("method", "?"), "url": url,
            "request": {"headers": req.get("headers", {}), "body": self._parse(req.get("postData"))},
            "response": None,
        }

    def on_response(self, event: dict):
        rid = event.get("requestId")
        if rid not in self._pending: return
        resp = event.get("response", {})
        self._pending[rid]["response"] = {
            "status": resp.get("status"), "headers": resp.get("headers", {}), "body": None
        }

    async def on_loading_finished(self, event: dict, cdp_session):
        rid = event.get("requestId")
        if rid not in self._pending: return
        entry = self._pending.pop(rid)
        if not entry.get("response"): return
        try:
            body_resp = await cdp_session.send("Network.getResponseBody", {"requestId": rid})
            body_raw  = body_resp.get("body", "")
            if body_resp.get("base64Encoded"):
                import base64
                body_raw = base64.b64decode(body_raw).decode("utf-8", errors="replace")
            entry["response"]["body"] = self._parse(body_raw)
        except Exception:
            entry["response"]["body"] = "[body unavailable]"

        async with self._lock:
            self._counter += 1
            entry["id"] = self._counter
            self.entries.append(entry)

        status = entry["response"]["status"] or "?"
        ok     = isinstance(status, int) and status < 300
        color  = "\033[92m" if ok else "\033[91m"
        reset  = "\033[0m"
        print(f"{color}[CDP #{self._counter:03d}] {entry['method']} {status}{reset} "
              f"{entry['url'].replace('https://','')[:85]}")

    def save(self, output_dir: Path) -> Path:
        output_dir.mkdir(parents=True, exist_ok=True)
        ts   = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = output_dir / f"cdp_capture_{ts}.json"
        domains = sorted(set(
            e["url"].split("/")[2] for e in self.entries if "/" in e["url"]
        ))
        data = {
            "meta": {
                "tool":           "CDPCapture v2.0",
                "captured_at":    self.start_time,
                "finished_at":    datetime.now().isoformat(),
                "total_requests": len(self.entries),
                "capture_all":    self.capture_all,
                "target_domains": self.target_domains,
                "domains_found":  domains,
            },
            "requests": self.entries,
        }
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        return path


# ══════════════════════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════════════════════

async def run(args):
    target_domains = args.domains if args.domains else DEFAULT_TARGET_DOMAINS
    capture_all    = args.all or not target_domains
    start_url      = args.url or DEFAULT_START_URL
    cdp_url        = getattr(args, 'cdp_url', None)

    engine = CDPCaptureEngine(target_domains, DEFAULT_SKIP_DOMAINS, capture_all)

    # ── MODE A: Connect to already-running browser via CDP ──
    if cdp_url:
        print("\n" + "═"*60)
        print("CDP Traffic Capture — CONNECT MODE")
        print("═"*60)
        print(f"  CDP Endpoint: {cdp_url}")
        mode = "ALL domains" if capture_all else f"{len(target_domains)} domains: {', '.join(target_domains)}"
        print(f"  Mode:         {mode}")
        print("═"*60)
        print("Attaching to running browser → Ctrl+C to stop and save")
        print("═"*60 + "\n")

        async with async_playwright() as pw:
            try:
                browser = await pw.chromium.connect_over_cdp(cdp_url)
            except Exception as e:
                print(f"[ERROR] Cannot connect to {cdp_url}: {e}")
                print("  → Make sure browser was launched with --remote-debugging-port=9222")
                print("  → Check: curl http://localhost:9222/json/version")
                return None

            # Attach to all existing contexts/pages
            contexts = browser.contexts
            if not contexts:
                print("[WARN] No browser contexts found. Try opening a tab in the browser.")
                contexts = [await browser.new_context()]

            async def attach_cdp_to_page(page, context):
                try:
                    cdp = await context.new_cdp_session(page)
                    await cdp.send("Network.enable", {
                        "maxTotalBufferSize":    100 * 1024 * 1024,
                        "maxResourceBufferSize":  50 * 1024 * 1024,
                        "maxPostDataSize":        10 * 1024 * 1024,
                    })
                    cdp.on("Network.requestWillBeSent", lambda e: engine.on_request(e))
                    cdp.on("Network.responseReceived",  lambda e: engine.on_response(e))
                    cdp.on("Network.loadingFinished",
                           lambda e: asyncio.ensure_future(engine.on_loading_finished(e, cdp)))
                    url_hint = page.url[:60] if page.url else "(blank)"
                    print(f"  [✓] Attached CDP to tab: {url_hint}")
                except Exception as ex:
                    print(f"  [!] CDP attach failed: {ex}")

            total_pages = 0
            for ctx in contexts:
                for page in ctx.pages:
                    await attach_cdp_to_page(page, ctx)
                    total_pages += 1
                # Also listen for new tabs opened in this context
                ctx.on("page", lambda p, c=ctx: asyncio.ensure_future(attach_cdp_to_page(p, c)))

            print(f"\n[✓] Monitoring {total_pages} tab(s) — browse normally in your browser...\n")

            try:
                while True:
                    await asyncio.sleep(1)
            except (KeyboardInterrupt, asyncio.CancelledError):
                print()

            saved = engine.save(OUTPUT_DIR)
            print(f"\nSaved {len(engine.entries)} requests → {saved}")
            try: await browser.close()
            except Exception: pass

        return saved

    # ── MODE B: Launch a new browser (original behavior) ──
    PROFILE_DIR.mkdir(parents=True, exist_ok=True)

    # Try to find real Chrome on Windows first
    chrome_candidates = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
        "/usr/bin/google-chrome", "/usr/bin/chromium-browser", "/usr/bin/chromium",
    ]
    real_chrome = next((p for p in chrome_candidates if os.path.exists(p)), None)

    print("\n" + "═"*60)
    print("CDP Traffic Capture")
    print("═"*60)
    print(f"  Chrome:  {real_chrome or 'Playwright Chromium (fallback)'}")
    print(f"  Profile: {PROFILE_DIR}")
    print(f"  URL:     {start_url}")
    mode = "ALL domains" if capture_all else f"{len(target_domains)} domains"
    print(f"  Mode:    {mode}")
    print("═"*60)
    print("Interact with the browser → Ctrl+C to stop and save")
    print("═"*60 + "\n")

    async with async_playwright() as pw:
        launch_kw = dict(
            user_data_dir=str(PROFILE_DIR),
            headless=False,
            no_viewport=True,
            args=[
                "--start-maximized",
                "--disable-blink-features=AutomationControlled",
                "--disable-infobars",
                "--no-first-run",
            ],
            ignore_default_args=["--enable-automation"],
        )
        if real_chrome:
            launch_kw["executable_path"] = real_chrome

        context = await pw.chromium.launch_persistent_context(**launch_kw)

        async def attach_cdp(page):
            try:
                cdp = await context.new_cdp_session(page)
                await cdp.send("Network.enable", {
                    "maxTotalBufferSize":    100 * 1024 * 1024,
                    "maxResourceBufferSize":  50 * 1024 * 1024,
                    "maxPostDataSize":        10 * 1024 * 1024,
                })
                cdp.on("Network.requestWillBeSent", lambda e: engine.on_request(e))
                cdp.on("Network.responseReceived",  lambda e: engine.on_response(e))
                cdp.on("Network.loadingFinished",
                       lambda e: asyncio.ensure_future(engine.on_loading_finished(e, cdp)))
            except Exception as ex:
                print(f"Warning: CDP attach failed: {ex}")

        for p in context.pages: await attach_cdp(p)
        context.on("page", lambda p: asyncio.ensure_future(attach_cdp(p)))

        pages = context.pages
        tab   = pages[0] if pages else await context.new_page()
        if start_url != "about:blank":
            await tab.goto(start_url, wait_until="domcontentloaded")

        try:
            while True:
                await asyncio.sleep(1)
                if not context.pages: break
        except (KeyboardInterrupt, asyncio.CancelledError):
            print()

        saved = engine.save(OUTPUT_DIR)
        print(f"\nSaved {len(engine.entries)} requests → {saved}")
        try: await context.close()
        except Exception: pass

    return saved


def main():
    parser = argparse.ArgumentParser(description="CDP Browser Traffic Capture")
    parser.add_argument("--url",     type=str, default=DEFAULT_START_URL,
                        help="URL to open when launching new browser")
    parser.add_argument("--domains", nargs="+", default=[],
                        help="Filter: only capture these domains")
    parser.add_argument("--all",     action="store_true",
                        help="Capture all domains")
    parser.add_argument("--output",  type=str,
                        help="Output directory for capture JSON")
    parser.add_argument("--cdp-url", type=str, dest="cdp_url", default=None,
                        help="Connect to already-running browser CDP endpoint "
                             "(e.g. http://localhost:9222). "
                             "Browser must be started with --remote-debugging-port=9222")
    args = parser.parse_args()

    if args.output:
        global OUTPUT_DIR
        OUTPUT_DIR = Path(args.output)

    try:
        asyncio.run(run(args))
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
