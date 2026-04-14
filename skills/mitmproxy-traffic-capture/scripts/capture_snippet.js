/**
 * capture_snippet.js — Browser Console Traffic Capture Snippet
 * ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 * Paste into browser DevTools Console (F12) to capture XHR/fetch.
 * No installation required. Works on any website immediately.
 *
 * Usage:
 *   1. Open F12 → Console tab
 *   2. Paste this entire snippet → Enter
 *   3. Interact with the page
 *   4. Call: downloadCapture() to download JSON file
 *   5. Call: showCapture()     to print to console
 *
 * Filter by domain: set TARGET_DOMAINS or leave [] to capture ALL
 */

(function() {
  'use strict';

  // ════════════════════════════════════════════════════
  // CONFIGURE
  // ════════════════════════════════════════════════════
  const TARGET_DOMAINS = [];        // [] = capture ALL. E.g. ['api.myapp.com']
  const SKIP_EXTENSIONS = ['.js', '.css', '.png', '.ico', '.woff2', '.svg', '.gif', '.jpg'];
  const MAX_BODY_CHARS = 5000;
  // ════════════════════════════════════════════════════

  const captured = [];
  let counter = 0;
  const startTime = new Date().toISOString();

  function shouldCapture(url) {
    if (SKIP_EXTENSIONS.some(e => url.toLowerCase().endsWith(e))) return false;
    if (!TARGET_DOMAINS.length) return true;
    return TARGET_DOMAINS.some(d => url.includes(d));
  }

  function safeBody(body) {
    if (!body) return null;
    if (typeof body === 'object') return body;
    if (typeof body === 'string') {
      try { return JSON.parse(body); } catch (_) {}
      return body.length > MAX_BODY_CHARS ? body.slice(0, MAX_BODY_CHARS) + '...[truncated]' : body;
    }
    return String(body);
  }

  // ── Intercept fetch ────────────────────────────────
  const _fetch = window.fetch;
  window.fetch = async function(input, init = {}) {
    const url    = typeof input === 'string' ? input : input.url;
    const method = (init.method || 'GET').toUpperCase();
    if (!shouldCapture(url)) return _fetch(input, init);

    const reqBody = safeBody(init.body || null);
    const res     = await _fetch(input, init);
    const clone   = res.clone();
    let respBody  = null;
    try {
      const text = await clone.text();
      try { respBody = JSON.parse(text); } catch (_) { respBody = text.slice(0, MAX_BODY_CHARS); }
    } catch (_) {}

    const entry = {
      id:        ++counter,
      timestamp: new Date().toISOString(),
      source:    'fetch',
      method,
      url,
      request:   { body: reqBody, headers: Object.fromEntries(new Headers(init.headers || {}).entries()) },
      response:  { status: res.status, body: respBody },
    };
    captured.push(entry);
    console.log(`%c[CAP #${entry.id}] ${method} ${res.status} ${url.replace('https://','').slice(0,80)}`,
      res.ok ? 'color:#22c55e' : 'color:#ef4444');
    return res;
  };

  // ── Intercept XMLHttpRequest ───────────────────────
  const _open = XMLHttpRequest.prototype.open;
  const _send = XMLHttpRequest.prototype.send;

  XMLHttpRequest.prototype.open = function(method, url, ...rest) {
    this._cap = { method: method.toUpperCase(), url, headers: {} };
    return _open.call(this, method, url, ...rest);
  };

  const _setRequestHeader = XMLHttpRequest.prototype.setRequestHeader;
  XMLHttpRequest.prototype.setRequestHeader = function(name, value) {
    if (this._cap) this._cap.headers[name] = value;
    return _setRequestHeader.call(this, name, value);
  };

  XMLHttpRequest.prototype.send = function(body) {
    if (this._cap && shouldCapture(this._cap.url)) {
      const cap = this._cap;
      cap.reqBody = safeBody(body);
      this.addEventListener('loadend', () => {
        let respBody = null;
        try { respBody = JSON.parse(this.responseText); } catch (_) {
          respBody = this.responseText?.slice(0, MAX_BODY_CHARS);
        }
        const entry = {
          id:        ++counter,
          timestamp: new Date().toISOString(),
          source:    'xhr',
          method:    cap.method,
          url:       cap.url,
          request:   { body: cap.reqBody, headers: cap.headers },
          response:  { status: this.status, body: respBody },
        };
        captured.push(entry);
        console.log(`%c[CAP #${entry.id}] ${cap.method} ${this.status} ${cap.url.replace('https://','').slice(0,80)}`,
          this.status < 300 ? 'color:#22c55e' : 'color:#ef4444');
      });
    }
    return _send.call(this, body);
  };

  // ── Public API ─────────────────────────────────────
  window._captureData = captured;

  window.showCapture = function(filter = '') {
    const list = filter ? captured.filter(e => e.url.includes(filter)) : captured;
    console.log(`\n📊 ${list.length} captured requests (filter: '${filter || 'none'}'):`);
    list.forEach(e => {
      console.group(`#${e.id} ${e.method} ${e.response.status} ${e.url.slice(0, 80)}`);
      console.log('Request:', e.request);
      console.log('Response:', e.response);
      console.groupEnd();
    });
  };

  window.downloadCapture = function(filename) {
    const ts   = new Date().toISOString().replace(/[:.]/g, '-').slice(0, 19);
    const name = filename || `cdp_browser_${ts}.json`;
    const data = JSON.stringify({
      meta: {
        tool: 'capture_snippet.js v2.0',
        started_at: startTime,
        finished_at: new Date().toISOString(),
        total_requests: captured.length,
        page_url: location.href,
        target_domains: TARGET_DOMAINS,
      },
      requests: captured
    }, null, 2);
    const blob = new Blob([data], { type: 'application/json' });
    const a    = Object.assign(document.createElement('a'), {
      href: URL.createObjectURL(blob), download: name
    });
    a.click();
    console.log(`✅ Downloaded: ${name} (${captured.length} requests)`);
  };

  window.clearCapture = function() {
    captured.length = 0;
    counter = 0;
    console.log('🗑 Capture cleared');
  };

  console.log('%c✅ Traffic Capture Active!', 'color:#22c55e;font-weight:bold;font-size:14px');
  console.log('%c  → downloadCapture()   — download JSON file', 'color:#94a3b8');
  console.log('%c  → showCapture()       — print to console', 'color:#94a3b8');
  console.log('%c  → showCapture("api")  — filter by URL keyword', 'color:#94a3b8');
  console.log('%c  → clearCapture()      — reset capture buffer', 'color:#94a3b8');
  console.log('%c  → _captureData        — raw array reference', 'color:#94a3b8');
})();
