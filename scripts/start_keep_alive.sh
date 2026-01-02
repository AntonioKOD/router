#!/bin/bash
# Start keep-alive daemon in background

DAEMON_SCRIPT="$(dirname "$0")/../keep_alive_daemon.py"
PID_FILE="$HOME/router/.router/keep_alive.pid"
LOG_FILE="$HOME/router/.router/keep_alive.log"

# Check if already running
if [ -f "$PID_FILE" ]; then
    PID=$(cat "$PID_FILE")
    if ps -p "$PID" > /dev/null 2>&1; then
        echo "⚠️  Keep-alive daemon already running (PID: $PID)"
        echo "   Use 'stop_keep_alive.sh' to stop it"
        exit 1
    else
        # Remove stale PID file
        rm -f "$PID_FILE"
    fi
fi

# Start daemon
echo "🔄 Starting keep-alive daemon..."
nohup python3 "$DAEMON_SCRIPT" > "$LOG_FILE" 2>&1 &
DAEMON_PID=$!

# Save PID
mkdir -p "$(dirname "$PID_FILE")"
echo "$DAEMON_PID" > "$PID_FILE"

echo "✅ Keep-alive daemon started (PID: $DAEMON_PID)"
echo "   PID file: $PID_FILE"
echo "   Log file: $LOG_FILE"
echo ""
echo "💡 To stop: ./scripts/stop_keep_alive.sh"
echo "💡 To view logs: tail -f $LOG_FILE"



