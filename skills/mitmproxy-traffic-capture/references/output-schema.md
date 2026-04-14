# Output Schema — mitmproxy-traffic-capture
# All capture outputs must conform to this schema.

---

## Capture File (JSON)

**Filename:** `captures/capture_YYYYMMDD_HHMMSS.json`

```json
{
  "session": {
    "id": "capture_20260414_115300",
    "timestamp": "2026-04-14T11:53:00+07:00",
    "duration_seconds": 120,
    "mode": "method_b",
    "target_app": "MyDesktopApp.exe",
    "platform": "windows",
    "capture_all": false,
    "target_domains": ["api.example.com", "auth.example.com"]
  },
  "summary": {
    "total_requests": 47,
    "unique_domains": 3,
    "post_requests": 12,
    "errors_4xx": 2,
    "errors_5xx": 0
  },
  "requests": [
    {
      "id": 1,
      "timestamp": "2026-04-14T11:53:05+07:00",
      "method": "POST",
      "url": "https://api.example.com/v1/auth/login",
      "request_headers": {
        "Content-Type": "application/json",
        "User-Agent": "MyDesktopApp/1.0"
      },
      "request_body": {
        "username": "user@example.com",
        "password": "***REDACTED***"
      },
      "response_status": 200,
      "response_headers": {
        "Content-Type": "application/json",
        "Set-Cookie": "session=***REDACTED***"
      },
      "response_body": {
        "token": "eyJhbGciO...[REDACTED]",
        "expires_in": 3600,
        "user_id": "usr_12345"
      },
      "duration_ms": 234
    }
  ]
}
```

---

## Analysis Report (Markdown)

**Filename:** `captures/capture_YYYYMMDD_HHMMSS_analysis.md`

Required sections in this order:

```markdown
# Capture Analysis — [App Name] — [Date]

## Summary
- Total requests: N
- Unique domains: N
- POST requests: N
- Error responses (4xx/5xx): N/N
- Capture duration: Xs
- Capture mode: [method_a | method_b | cdp | transparent]

## Discovered Endpoints

| Method | Path | Status | Notes |
|--------|------|--------|-------|
| POST | /v1/auth/login | 200 | Returns JWT |
| GET  | /v1/user/profile | 200 | Auth required |

## Authentication Mechanism
- Type: [Bearer JWT / API Key / Cookie / None]
- Token location: [Authorization header / Cookie / Query param]
- Token format: [JWT / opaque / custom]
- Token lifetime: [from response or header]

## Notable Findings
- [Any interesting patterns, unusually large payloads, polling behavior]

## Error Responses
| Method | Path | Status | Body Summary |
|--------|------|--------|-------------|

## Recommendations
- [Next steps for analysis, automation, or further investigation]
```

---

## Findings JSON (Optional)

**Filename:** `captures/capture_YYYYMMDD_HHMMSS_findings.json`

```json
{
  "endpoints": [
    {
      "method": "POST",
      "path": "/v1/auth/login",
      "domain": "api.example.com",
      "auth_required": false,
      "returns_token": true,
      "token_field": "token"
    }
  ],
  "auth": {
    "type": "bearer_jwt",
    "header": "Authorization",
    "prefix": "Bearer "
  },
  "rate_limits": {
    "detected": false
  }
}
```
