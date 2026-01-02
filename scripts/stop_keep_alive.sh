#!/bin/bash
# Stop keep-alive daemon

PID_FILE="$HOME/router/.router/keep_alive.pid"

if [ ! -f "$PID_FILE" ]; then
    echo "❌ Keep-alive daemon not running (no PID file found)"
    exit 1
fi

PID=$(cat "$PID_FILE")

if ! ps -p "$PID" > /dev/null 2>&1; then
    echo "⚠️  Keep-alive daemon not running (stale PID file)"
    rm -f "$PID_FILE"
    exit 1
fi

echo "🔄 Stopping keep-alive daemon (PID: $PID)..."
kill "$PID"

# Wait for process to stop
for i in {1..10}; do
    if ! ps -p "$PID" > /dev/null 2>&1; then
        break
    fi
    sleep 1
done

if ps -p "$PID" > /dev/null 2>&1; then
    echo "⚠️  Process didn't stop, forcing kill..."
    kill -9 "$PID"
fi

rm -f "$PID_FILE"
echo "✅ Keep-alive daemon stopped"



