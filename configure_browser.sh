#!/bin/bash
# Browser Proxy Configuration Helper
# This script helps configure browsers to use the AnyIP.io proxy

SESSION_FILE="$HOME/router/.router/session.json"
ACTIVE_PROXY_FILE="$HOME/router/.router/active_proxy.json"

if [ ! -f "$SESSION_FILE" ]; then
    echo "❌ No active session found. Run 'router target <IP>' first."
    exit 1
fi

# Extract proxy info from session
PROXY_URL=$(python3 -c "
import json
import sys
try:
    with open('$SESSION_FILE', 'r') as f:
        session = json.load(f)
    proxy = session.get('current_proxy', {}).get('connection_string', '')
    if proxy:
        # Extract host and port
        from urllib.parse import urlparse
        parsed = urlparse(proxy)
        print(f'{parsed.hostname}:{parsed.port}')
    else:
        sys.exit(1)
except:
    sys.exit(1)
" 2>/dev/null)

if [ -z "$PROXY_URL" ]; then
    echo "❌ Could not extract proxy URL from session"
    exit 1
fi

HOST=$(echo $PROXY_URL | cut -d: -f1)
PORT=$(echo $PROXY_URL | cut -d: -f2)

echo "🌐 Browser Proxy Configuration"
echo "══════════════════════════════"
echo ""
echo "Proxy Server: $HOST"
echo "Port: $PORT"
echo ""
echo "📋 Manual Configuration Instructions:"
echo ""
echo "1. Chrome/Chromium/Edge:"
echo "   - Close all browser windows"
echo "   - Open terminal and run:"
echo "     open -a 'Google Chrome' --args --proxy-server='http://$HOST:$PORT'"
echo ""
echo "2. Firefox:"
echo "   - Go to: Preferences → General → Network Settings → Settings"
echo "   - Select 'Manual proxy configuration'"
echo "   - HTTP Proxy: $HOST"
echo "   - Port: $PORT"
echo "   - Check 'Use this proxy server for all protocols'"
echo "   - Click OK"
echo ""
echo "3. Safari:"
echo "   - System Preferences → Network → Advanced → Proxies"
echo "   - Check 'Web Proxy (HTTP)' and 'Secure Web Proxy (HTTPS)'"
echo "   - Server: $HOST, Port: $PORT"
echo ""
echo "4. System-Wide (macOS):"
echo "   - Run: router target <IP> --system-wide"
echo "   - Or manually: System Preferences → Network → Advanced → Proxies"
echo ""
echo "🔍 Test your connection:"
echo "   curl --proxy http://$HOST:$PORT https://ipinfo.io/json"
echo ""



