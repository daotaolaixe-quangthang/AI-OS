#!/usr/bin/env bash
# ════════════════════════════════════════════════════════════
# start_capture.sh — Universal mitmproxy Capture (Linux/macOS)
# ════════════════════════════════════════════════════════════
# Supports: Ubuntu, Debian, Arch, macOS
# Usage:
#   chmod +x start_capture.sh
#   ./start_capture.sh
#   ./start_capture.sh --port 8888
#   ./start_capture.sh --all           # capture ALL domains
#   ./start_capture.sh --transparent   # Mode 3: iptables (requires sudo)

set -euo pipefail

PROXY_PORT="${MITM_PORT:-8080}"
PROXY_HOST="127.0.0.1"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CERT_PATH="$HOME/.mitmproxy/mitmproxy-ca-cert.pem"

# Locate capture_addon.py
if [ -f "$SCRIPT_DIR/capture_addon.py" ]; then
    CAPTURE_SCRIPT="$SCRIPT_DIR/capture_addon.py"
elif [ -f "$(dirname "$SCRIPT_DIR")/scripts/capture_addon.py" ]; then
    CAPTURE_SCRIPT="$(dirname "$SCRIPT_DIR")/scripts/capture_addon.py"
else
    CAPTURE_SCRIPT=""
fi

TRANSPARENT=false
for arg in "$@"; do
    case "$arg" in
        --port=*)   PROXY_PORT="${arg#--port=}" ;;
        --transparent) TRANSPARENT=true ;;
    esac
done

# ── Colors ──────────────────────────────────────────────────
GREEN='\033[0;32m'; YELLOW='\033[1;33m'; RED='\033[0;31m'; NC='\033[0m'

echo
echo "════════════════════════════════════════════════════"
echo "   Universal mitmproxy Traffic Capture (Linux)"
echo "   Port: $PROXY_HOST:$PROXY_PORT"
echo "════════════════════════════════════════════════════"
echo "   Addon: ${CAPTURE_SCRIPT:-[none]}"
echo "   Cert:  $CERT_PATH"
echo "════════════════════════════════════════════════════"
echo

# ── Check mitmdump ──────────────────────────────────────────
if ! command -v mitmdump &>/dev/null; then
    echo -e "${RED}[ERROR] mitmdump not found. Run: pip install mitmproxy${NC}"
    exit 1
fi
echo -e "${GREEN}[OK] mitmdump: $(mitmdump --version 2>&1 | head -1)${NC}"

# ── Generate CA cert if missing ─────────────────────────────
if [ ! -f "$CERT_PATH" ]; then
    echo "[SETUP] Generating mitmproxy CA certificate..."
    mitmdump --listen-port $PROXY_PORT &
    MITM_SETUP_PID=$!
    sleep 2
    kill $MITM_SETUP_PID 2>/dev/null || true
    wait $MITM_SETUP_PID 2>/dev/null || true
    echo -e "${GREEN}[OK] Cert generated at $CERT_PATH${NC}"

    # Auto-install cert on Ubuntu/Debian
    if command -v update-ca-certificates &>/dev/null; then
        sudo cp "$CERT_PATH" /usr/local/share/ca-certificates/mitmproxy.crt
        sudo update-ca-certificates --fresh 2>/dev/null || true
        echo -e "${GREEN}[OK] CA cert installed system-wide${NC}"
    fi
fi

# ── Enable proxy env ─────────────────────────────────────────
echo "[1/3] Setting proxy environment variables..."
export http_proxy="http://$PROXY_HOST:$PROXY_PORT"
export https_proxy="http://$PROXY_HOST:$PROXY_PORT"
export HTTP_PROXY="http://$PROXY_HOST:$PROXY_PORT"
export HTTPS_PROXY="http://$PROXY_HOST:$PROXY_PORT"
export REQUESTS_CA_BUNDLE="$CERT_PATH"
export SSL_CERT_FILE="$CERT_PATH"
echo -e "${GREEN}[OK] Proxy env set${NC}"

# ── Transparent mode (Mode 3) ────────────────────────────────
if [ "$TRANSPARENT" = true ]; then
    echo -e "${YELLOW}[2/3] Transparent mode: redirecting TCP 80/443 via iptables (sudo required)${NC}"
    sudo iptables -t nat -A OUTPUT -p tcp --dport 80  -j REDIRECT --to-port $PROXY_PORT
    sudo iptables -t nat -A OUTPUT -p tcp --dport 443 -j REDIRECT --to-port $PROXY_PORT
    MITM_MODE="--mode transparent"
else
    MITM_MODE=""
fi

# ── Cleanup trap (runs on EXIT, INT, TERM) ───────────────────
cleanup() {
    echo
    echo "[3/3] Cleaning up..."

    # Stop mitmdump
    kill $MITM_PID 2>/dev/null || true
    wait $MITM_PID 2>/dev/null || true

    # Remove transparent iptables rules if active
    if [ "$TRANSPARENT" = true ]; then
        sudo iptables -t nat -D OUTPUT -p tcp --dport 80  -j REDIRECT --to-port $PROXY_PORT 2>/dev/null || true
        sudo iptables -t nat -D OUTPUT -p tcp --dport 443 -j REDIRECT --to-port $PROXY_PORT 2>/dev/null || true
        echo -e "${GREEN}[OK] iptables rules removed${NC}"
    fi

    # Clear proxy env vars
    unset http_proxy https_proxy HTTP_PROXY HTTPS_PROXY REQUESTS_CA_BUNDLE SSL_CERT_FILE
    echo -e "${GREEN}[OK] Proxy env cleared${NC}"

    # Verify internet connectivity
    if curl -s --max-time 3 https://google.com -o /dev/null; then
        echo -e "${GREEN}[OK] Internet working normally${NC}"
    else
        echo -e "${YELLOW}[WARN] Internet check failed — verify manually${NC}"
    fi

    # Auto-analyze latest capture file
    LATEST=$(ls -t captures/capture_*.json captures/cdp_capture_*.json 2>/dev/null | head -1 || true)
    if [ -n "$LATEST" ] && command -v python3 &>/dev/null; then
        echo
        echo "Running analyzer on $LATEST..."
        python3 "$SCRIPT_DIR/analyze.py" "$LATEST" 2>/dev/null || true
    fi
}
trap cleanup EXIT INT TERM

# ── Start mitmdump ───────────────────────────────────────────
echo "[2/3] Starting mitmdump on port $PROXY_PORT..."
echo "      Press Ctrl+C to stop and save results."
echo

if [ -n "$CAPTURE_SCRIPT" ]; then
    mitmdump -s "$CAPTURE_SCRIPT" --listen-port $PROXY_PORT --ssl-insecure --quiet $MITM_MODE &
else
    mitmdump --listen-port $PROXY_PORT --ssl-insecure --quiet $MITM_MODE &
fi
MITM_PID=$!

echo -e "${GREEN}[OK] mitmdump started (PID=$MITM_PID)${NC}"
echo "     Proxy: $PROXY_HOST:$PROXY_PORT"
echo

# Wait for background process
wait $MITM_PID
