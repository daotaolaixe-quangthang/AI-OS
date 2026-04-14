# Examples — mitmproxy Traffic Capture
# Các pattern thực tế — áp dụng cho mọi project

---

## Example 1: Chạy capture đầy đủ Mode 1 (Proxy)

```powershell
# Scripts đã sẵn sàng trong .agents/skills — không cần copy
$SKILL = ".agents\skills\mitmproxy_traffic_capture\scripts"

# (Tuỳ chọn) Giới hạn domain capture trong capture_addon.py:
# TARGET_DOMAINS = ["api.yourapp.com"]   ← thay bằng domain thực của app
# Mặc định ["*"] = capture ALL

# RECOMMENDED: Launcher tự động (tự bật proxy, tự tắt khi Ctrl+C)
& "$SKILL\start_capture.bat"

# Hoặc manual:
# mitmdump -s "$SKILL\capture_addon.py" --listen-port 8080 --ssl-insecure --quiet

# Launch target app (ở terminal khác)
# & "<path-to-your-app.exe>"   ← thay bằng app cần audit

# → Thao tác app 1-2 phút
# → Ctrl+C tại terminal capture
# → File tự lưu vào scripts/ folder: capture_YYYYMMDD_HHMMSS.json
```

**Output console của capture_addon.py:**
```
#001 POST 200 api.yourapp.com/api/v1/auth/token
#002 POST 200 api.yourapp.com/api/v1/subscription/heartbeat
#003 GET  200 api.yourapp.com/api/v1/user/profile
#004 POST 200 uploads.yourapp.com/v1/files/upload
#005 GET  200 cdn.yourapp.com/assets/manifest.json
```

---

## Example 2: Custom Python script capture với requests

```python
# Nếu viết Python script cần đi qua mitmproxy
import os, requests

# Set proxy trước khi gọi
os.environ['HTTPS_PROXY'] = 'http://127.0.0.1:8080'
os.environ['REQUESTS_CA_BUNDLE'] = os.path.expandvars(
    r'%USERPROFILE%\.mitmproxy\mitmproxy-ca-cert.pem'
)

# Gọi API bình thường — mitmproxy sẽ bắt
resp = requests.post(
    'https://api.yourapp.com/api/v1/subscription/heartbeat',
    json={'device_id': 'test-123'},
    headers={'Authorization': 'Bearer eyJ...'}
)
print(resp.status_code, resp.json())
```

---

## Example 3: Custom mitmdump addon tối giản (capture all)

```python
# all_capture.py — bắt TẤT CẢ traffic, không filter domain
import json
from datetime import datetime
from pathlib import Path
from mitmproxy import http

entries = []

class CaptureAll:
    def response(self, flow: http.HTTPFlow):
        url = flow.request.pretty_url
        # Bỏ qua static assets
        if any(url.endswith(ext) for ext in ['.js', '.css', '.png', '.ico', '.woff2']):
            return
        
        entries.append({
            "ts": datetime.now().isoformat(),
            "method": flow.request.method,
            "url": url,
            "status": flow.response.status_code,
            "req_body": flow.request.text[:2000] if flow.request.text else None,
            "resp_body": flow.response.text[:2000] if flow.response.text else None,
        })
        print(f"[{flow.request.method}] {flow.response.status_code} {url[:80]}")
    
    def done(self):
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        out = Path(__file__).parent / f"all_capture_{ts}.json"
        out.write_text(json.dumps(entries, indent=2, ensure_ascii=False), encoding='utf-8')
        print(f"\nSaved {len(entries)} requests → {out.name}")

addons = [CaptureAll()]
```

Chạy:
```powershell
mitmdump -s all_capture.py --listen-port 8080 --ssl-insecure --quiet
```

---

## Example 4: Đọc capture JSON và filter bằng Python

```python
import json
import glob
from pathlib import Path

# Tự động tìm file mới nhất từ captures/ folder
for search_dir in [Path("./captures"), Path(".")]:
    files = sorted(
        list(search_dir.glob("capture_*.json")) +
        list(search_dir.glob("cdp_capture_*.json"))
    )
    if files:
        break

latest = files[-1] if files else None
if not latest:
    print("No capture file found!")
    exit(1)

print(f"Reading: {latest.name}")

with open(latest, encoding='utf-8') as f:
    data = json.load(f)

reqs = data["requests"]
print(f"Total: {len(reqs)} requests")
print(f"Python: {sum(1 for r in reqs if r.get('source')=='PYTHON_HTTPX')}")
print(f"Browser: {sum(1 for r in reqs if 'BROWSER' in r.get('source',''))}")

# ── Filter patterns ──────────────────────────────────────

# 1. Chỉ xem heartbeat requests
heartbeats = [r for r in reqs if 'heartbeat' in r['url']]

# 2. Xem response của heartbeat
for hb in heartbeats:
    resp_body = hb['response']['body']
    print(f"\nHeartbeat response:")
    print(json.dumps(resp_body, indent=2, ensure_ascii=False))

# 3. Extract Bearer token từ request
for r in reqs[:5]:
    auth = r['request']['headers'].get('authorization', '')
    if auth.startswith('Bearer '):
        print(f"\nToken (truncated): {auth[7:37]}...")

# 4. Lấy tất cả unique URLs
urls = sorted(set(r['url'].split('?')[0] for r in reqs))
for u in urls:
    print(f"  {u}")
```

---

## Example 5: Fake response tùy chỉnh (không phải license)

```python
# custom_fake.py — Fake response cho endpoint cụ thể
from mitmproxy import http
import json

TARGET_HOST = "api.example.com"

class CustomFake:
    def request(self, flow: http.HTTPFlow):
        if flow.request.host != TARGET_HOST:
            return
        
        path = flow.request.path
        
        # Fake /api/user/profile → return custom user data
        if path.startswith('/api/user/profile'):
            fake_data = {
                "id": "user-999",
                "name": "Test User",
                "plan": "ENTERPRISE",
                "credits": 99999
            }
            content = json.dumps(fake_data).encode('utf-8')
            flow.response = http.Response.make(
                status_code=200,
                content=content,
                headers={"Content-Type": "application/json", "X-Faked": "1"}
            )
            print(f"[FAKE] {path} → 200 custom response")
        
        # Pass-through tất cả requests khác
        # (không set flow.response → mitmproxy forward bình thường)

addons = [CustomFake()]
```

Chạy:
```powershell
mitmdump -s custom_fake.py --listen-port 8080 --ssl-insecure
```

---

## Example 6: CDP Capture cho app Playwright custom

```python
# Tích hợp CDP capture vào Playwright script của bạn
import asyncio
import json
from playwright.async_api import async_playwright

TARGET_DOMAINS = ["api.example.com", "cdn.example.com"]
captured = []

async def main():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=False)
        page = await browser.new_page()
        
        # Attach CDP
        cdp = await browser.new_cdp_session(page)
        await cdp.send("Network.enable", {
            "maxTotalBufferSize": 50 * 1024 * 1024,
            "maxResourceBufferSize": 10 * 1024 * 1024,
        })
        
        pending = {}
        
        def on_request(event):
            url = event.get("request", {}).get("url", "")
            if any(d in url for d in TARGET_DOMAINS):
                pending[event["requestId"]] = {
                    "url": url,
                    "method": event["request"]["method"],
                    "headers": event["request"].get("headers", {}),
                    "body": event["request"].get("postData"),
                }
        
        def on_response(event):
            rid = event.get("requestId")
            if rid in pending:
                pending[rid]["status"] = event["response"]["status"]
        
        async def on_finished(event):
            rid = event.get("requestId")
            if rid not in pending:
                return
            entry = pending.pop(rid)
            try:
                body = await cdp.send("Network.getResponseBody", {"requestId": rid})
                entry["response_body"] = body.get("body", "")
            except:
                entry["response_body"] = "[unavailable]"
            captured.append(entry)
            print(f"[{entry['method']}] {entry.get('status','?')} {entry['url'][:80]}")
        
        cdp.on("Network.requestWillBeSent", on_request)
        cdp.on("Network.responseReceived", on_response)
        cdp.on("Network.loadingFinished", lambda e: asyncio.ensure_future(on_finished(e)))
        
        await page.goto("https://example.com")
        input("Thao tác xong, nhấn Enter để dừng...")
        
        # Lưu kết quả
        with open("cdp_capture.json", "w", encoding="utf-8") as f:
            json.dump(captured, f, indent=2, ensure_ascii=False)
        print(f"Saved {len(captured)} requests → cdp_capture.json")
        
        await browser.close()

asyncio.run(main())
```

---

## Example 7: Quick analyze một endpoint cụ thể

```python
# Tìm và in đầy đủ 1 endpoint từ capture file
import json, sys

SEARCH = sys.argv[1] if len(sys.argv) > 1 else "heartbeat"
CAPTURE_FILE = sys.argv[2] if len(sys.argv) > 2 else "capture_YYYYMMDD_HHMMSS.json"

with open(CAPTURE_FILE, encoding='utf-8') as f:
    data = json.load(f)

matches = [r for r in data["requests"] if SEARCH in r["url"]]
print(f"Found {len(matches)} matches for '{SEARCH}'")

for r in matches:
    print(f"\n{'='*60}")
    print(f"[{r.get('source','?')}] {r['method']} {r['response']['status']}")
    print(f"URL: {r['url']}")
    print(f"\nRequest body:")
    print(json.dumps(r['request']['body'], indent=2, ensure_ascii=False))
    print(f"\nResponse body:")
    print(json.dumps(r['response']['body'], indent=2, ensure_ascii=False))
```

Chạy:
```powershell
python quick_find.py heartbeat capture_YYYYMMDD_HHMMSS.json
python quick_find.py uploadImage cdp_capture_YYYYMMDD_HHMMSS.json
```

---

## Example 8: Verify fake response đang hoạt động

```python
# Kiểm tra fake server đang trả đúng response
import requests, os

PROXY  = {"http": "http://127.0.0.1:8080", "https": "http://127.0.0.1:8080"}
VERIFY = os.path.expandvars(r"%USERPROFILE%\.mitmproxy\mitmproxy-ca-cert.pem")

# Test endpoint bị fake (thay bằng endpoint thực của app)
resp = requests.post(
    "https://api.yourapp.com/api/v1/subscription/heartbeat",
    json={"device_id": "test-verify-001"},
    headers={"Authorization": "Bearer test.token.here"},
    proxies=PROXY,
    verify=VERIFY
)

print(f"Status: {resp.status_code}")
body = resp.json()
print(f"Response: {body}")

# Verify plan/tier nếu response có field này
print(f"Tier:   {body.get('subscription', {}).get('tier')}")
print(f"Action: {body.get('action')}")

# Test endpoint thứ 2 (thay thế cho phù hợp)
resp2 = requests.get(
    "https://api.yourapp.com/api/v1/config/keys",
    proxies=PROXY, verify=VERIFY
)
print(f"\nKeys: {resp2.json()}")
```
