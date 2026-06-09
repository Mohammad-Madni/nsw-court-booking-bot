#!/bin/bash
# stop.sh – Stops Celery Worker, Beat, and (optionally) Redis

LOG_DIR="$(cd "$(dirname "$0")" && pwd)/logs"

stop_pid() {
    local name=$1
    local pidfile=$2
    if [ -f "$pidfile" ]; then
        PID=$(cat "$pidfile")
        if kill -0 "$PID" 2>/dev/null; then
            kill "$PID" && echo "   $name (PID $PID) stopped."
        else
            echo "   $name not running."
        fi
        rm -f "$pidfile"
    else
        echo "   No PID file for $name — skipping."
    fi
}

echo "▶  Stopping Celery Worker..."
stop_pid "Celery Worker" "$LOG_DIR/worker.pid"

echo "▶  Stopping Celery Beat..."
stop_pid "Celery Beat" "$LOG_DIR/beat.pid"

echo ""
read -r -p "Stop Redis too? [y/N] " ans
if [[ "$ans" =~ ^[Yy]$ ]]; then
    brew services stop redis
    echo "   Redis stopped."
fi

echo "✅  Done."
