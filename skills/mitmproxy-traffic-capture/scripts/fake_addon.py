#!/usr/bin/env python3
"""
fake_addon.py — Universal mitmproxy Fake/Spoof Response Addon TEMPLATE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Template to fake any API response. Copy this file, then edit ROUTES.

Usage:
  mitmdump -s fake_addon.py --listen-port 8080 --ssl-insecure --quiet

Pattern:
  - Each entry in ROUTES is a URL pattern → fake response
  - App receives the fake response as if it were real
  - Requests not in ROUTES are forwarded normally to the real server
"""

import json
import datetime
from mitmproxy import http, ctx


# ══════════════════════════════════════════════════════════════
# CONFIGURE — edit routes to fake for your project
# ══════════════════════════════════════════════════════════════

TARGET_HOST = "api.yourapp.com"     # <- Change to your app's domain

# List of routes to fake
# Format: (url_contains, method, status_code, response_body_dict)
ROUTES = [
    # Examples:
    # ("/api/subscription", "POST", 200, {"plan": "PRO", "valid": True}),
    # ("/api/user/profile", "GET",  200, {"id": "123", "name": "Test", "role": "admin"}),
    # ("/api/feature-flags","GET",  200, {"all_features": True, "beta": True}),
    # ("/api/credits",      "GET",  200, {"balance": 99999, "plan": "enterprise"}),
]

# Pass-through mode: True = forward unmatched requests to real server
# False = return 200 OK for all unmatched requests
PASS_THROUGH_UNKNOWN = True

# ══════════════════════════════════════════════════════════════
# HELPERS
# ══════════════════════════════════════════════════════════════

def json_resp(flow: http.HTTPFlow, status: int, body: dict):
    """Write fake response into the flow."""
    content = json.dumps(body, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    flow.response = http.Response.make(
        status_code=status,
        content=content,
        headers={
            "Content-Type":   "application/json",
            "X-Faked-By":     "fake_addon.py",
            "X-Faked-At":     datetime.datetime.utcnow().isoformat() + "Z",
        },
    )
    ctx.log.info(f"[FAKE] {flow.request.method} {flow.request.path} → {status}")


def find_route(path: str, method: str):
    """Find a matching route in the ROUTES list."""
    for url_contains, route_method, status, body in ROUTES:
        if url_contains in path:
            if route_method == "*" or route_method == method:
                return status, body
    return None, None


# ══════════════════════════════════════════════════════════════
# ADDON
# ══════════════════════════════════════════════════════════════

class FakeAddon:

    def request(self, flow: http.HTTPFlow):
        # Only intercept TARGET_HOST
        if flow.request.host != TARGET_HOST:
            return

        path   = flow.request.path
        method = flow.request.method

        status, body = find_route(path, method)

        if status is not None:
            # Match found → inject fake response
            json_resp(flow, status, body)

        elif not PASS_THROUGH_UNKNOWN:
            # No match + pass-through disabled → return 200 empty
            ctx.log.info(f"[FAKE] {method} {path} → 200 OK (pass-through off)")
            json_resp(flow, 200, {"status": "ok", "faked": True})

        else:
            # Pass-through → forward normally to real server
            ctx.log.debug(f"[FAKE] {method} {path} → real server")


addons = [FakeAddon()]


# ══════════════════════════════════════════════════════════════
# HOW TO USE — Examples for real projects
# ══════════════════════════════════════════════════════════════
"""
EXAMPLE 1 — Fake subscription PRO tier:
  TARGET_HOST = "api.myapp.com"
  ROUTES = [
      ("/api/v1/subscription/status", "GET", 200, {
          "plan": "PRO", "active": True,
          "features": ["all"], "expires": "2099-12-31"
      }),
  ]

EXAMPLE 2 — Fake feature flags:
  TARGET_HOST = "flags.myapp.com"
  ROUTES = [
      ("/flags", "GET", 200, {
          "feature_x": True, "feature_y": True,
          "beta_access": True, "max_users": 9999
      }),
  ]

EXAMPLE 3 — Fake auth endpoint:
  TARGET_HOST = "auth.myapp.com"
  ROUTES = [
      ("/oauth/token", "POST", 200, {
          "access_token": "eyJhbGciOiJSUzI1NiJ9.fake",
          "token_type": "Bearer",
          "expires_in": 3600,
          "scope": "read write admin"
      }),
  ]

EXAMPLE 4 — Dynamic response from request body:
  # Override the class and read flow.request.content
  class SmartFake:
      def request(self, flow):
          if "heartbeat" in flow.request.path:
              try:
                  req_body = json.loads(flow.request.content)
                  device_id = req_body.get("device_id", "unknown")
              except Exception:
                  device_id = "unknown"
              json_resp(flow, 200, {
                  "action": "allow", "tier": "PRO",
                  "device_id": device_id  # Echo back from request
              })
  addons = [SmartFake()]
"""
