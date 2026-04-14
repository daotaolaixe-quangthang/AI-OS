# Scripts — Universal Traffic Capture Toolkit

Thư mục này chứa các **ready-to-run scripts** dùng cho mọi project.  
AI Agent dùng biến `$SKILL` (Windows) hoặc `SKILL=` (Linux) để reference scripts — không cần copy.

---

## 📦 Danh sách Scripts

| Script | Platform | Dùng khi | Chạy như thế nào |
|--------|----------|----------|------------------|
| `capture_addon.py` | Win + Linux | Mode 1: Proxy — mọi app | `mitmdump -s "$SKILL/capture_addon.py" --listen-port 8080` |
| `cdp_capture.py` | Win + Linux | Mode 2: Browser Chrome, OAuth OK | `python "$SKILL/cdp_capture.py"` |
| `analyze.py` | Win + Linux | Phân tích JSON → Markdown docs | `python "$SKILL/analyze.py" [file.json]` |
| `read_capture.py` | Win + Linux | Đọc nhanh, filter, tìm endpoint | `python "$SKILL/read_capture.py" [file.json]` |
| `fake_addon.py` | Win + Linux | Mode Fake: Spoof server response | `mitmdump -s "$SKILL/fake_addon.py" --listen-port 8080` |
| `start_capture.bat` | Windows | Launcher tự động bật/tắt proxy | `& "$SKILL\start_capture.bat"` |
| `start_capture.sh` | Linux/Mac | Launcher tự động bật/tắt proxy | `bash "$SKILL/start_capture.sh"` |
| `toggle_proxy.bat` | Windows | Bật/tắt System Proxy 1-click | `& "$SKILL\toggle_proxy.bat"` |
| `capture_snippet.js` | Browser | Mode 4: Paste vào F12 Console | F12 → Console → Paste → Enter |

---

## 🚀 Quick Start — 3 bước

### Windows (Mode 1 — Python/Electron app)
```powershell
# 1. Define skill path
$SKILL = ".agents\skills\mitmproxy_traffic_capture\scripts"

# 2. Chạy capture (tự bật proxy, tự tắt khi xong)
& "$SKILL\start_capture.bat"

# 3. Phân tích kết quả
python "$SKILL\analyze.py"
```

### Linux (Mode 1 — Python/Node app)
```bash
# 1. Define skill path
SKILL=".agents/skills/mitmproxy_traffic_capture/scripts"

# 2. Chạy
bash "$SKILL/start_capture.sh"

# 3. Phân tích
python3 "$SKILL/analyze.py"
```

### Mode 2 — Browser CDP (mọi platform)
```bash
python "$SKILL/cdp_capture.py" --url https://yourapp.com --all
```

### Mode Fake — Spoof response
```python
# Chỉnh TARGET_HOST và ROUTES trong fake_addon.py rồi chạy:
mitmdump -s "$SKILL/fake_addon.py" --listen-port 8080 --ssl-insecure
```

### Browser Console (không cần cài gì)
```
1. Mở F12 → Console
2. Paste nội dung capture_snippet.js
3. Thao tác trên web
4. Gọi: downloadCapture()
```

---

## 🔧 Cấu hình cho Project Mới

### capture_addon.py — Chỉnh TARGET_DOMAINS
```python
# Mặc định: capture ALL domains (["*"])
TARGET_DOMAINS = ["*"]

# Hoặc filter chỉ domain cụ thể:
TARGET_DOMAINS = ["api.yourapp.com", "cdn.yourapp.com"]
```

### cdp_capture.py — Chỉnh domain + URL
```python
DEFAULT_TARGET_DOMAINS = ["api.yourapp.com"]
DEFAULT_START_URL = "https://yourapp.com/dashboard"
```

### fake_addon.py — Chỉnh TARGET_HOST + ROUTES
```python
TARGET_HOST = "api.yourapp.com"
ROUTES = [
    ("/api/subscription", "POST", 200, {"plan": "PRO"}),
    ("/api/user",         "GET",  200, {"role": "admin"}),
]
```

---

## 📁 Output Files

| File | Từ script | Nội dung |
|------|-----------|---------|
| `capture_YYYYMMDD_HHMMSS.json` | `capture_addon.py` | Raw traffic log (Mode 1) |
| `cdp_capture_YYYYMMDD_HHMMSS.json` | `cdp_capture.py` | Raw traffic log (Mode 2) |
| `*_analysis.md` | `analyze.py` | Markdown API docs |
| `*_summary.json` | `analyze.py --format json` | JSON summary |

Output được lưu cùng thư mục với script (`.agents\skills\mitmproxy_traffic_capture\scripts\`), hoặc vào `captures/` ở project root nếu thư mục đó tồn tại (chỉ cdp_capture.py).

---

## ⚠️ Notes cho AI Agent

1. **Luôn dùng `$SKILL\start_capture.bat` (Win) / `$SKILL/start_capture.sh` (Linux)** — tự động cleanup proxy
2. **`capture_addon.py` mặc định `TARGET_DOMAINS = ["*"]`** — capture ALL để không bỏ sót
3. **`chrome_profile/`** trong thư mục này — giữ Google session cho CDP capture. **KHÔNG xóa**
4. **Sau capture** — luôn chạy `python "$SKILL/analyze.py"` để tạo Markdown docs
5. **Nếu port 8080 bị chiếm** — sửa `PROXY_PORT` trong bat/sh và `--listen-port` argument
6. **Trên Linux Mode 3 (transparent)** — dùng `bash "$SKILL/start_capture.sh" --transparent`

---

## 🔗 Liên quan

- **SKILL.md** — Hướng dẫn đầy đủ 4 mode + setup
- **examples.md** — Code examples thực tế
- **../../workflows/capture_traffic.md** — Step-by-step workflow
- **../../rules/capture_traffic_rules.md** — 12 rules bắt buộc
