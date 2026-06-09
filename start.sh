#!/bin/bash
# ─────────────────────────────────────────────────────────────────────────────
# start.sh  –  Auto-setup + Start Redis, Celery Worker, and Celery Beat (macOS)
# ─────────────────────────────────────────────────────────────────────────────

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
LOG_DIR="$PROJECT_DIR/logs"
VENV_DIR="$PROJECT_DIR/venv"

mkdir -p "$LOG_DIR"
cd "$PROJECT_DIR"

# ── 1. Check Homebrew ─────────────────────────────────────────────────────────
if ! command -v brew &>/dev/null; then
    echo "▶  Homebrew not found. Installing..."
    /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
    # Add brew to PATH for Apple Silicon Macs
    eval "$(/opt/homebrew/bin/brew shellenv)" 2>/dev/null || eval "$(/usr/local/bin/brew shellenv)" 2>/dev/null
else
    echo "✔  Homebrew already installed."
fi

# ── 2. Check Redis ────────────────────────────────────────────────────────────
if ! command -v redis-server &>/dev/null; then
    echo "▶  Redis not found. Installing..."
    brew install redis
else
    echo "✔  Redis already installed."
fi

# ── 3. Virtual environment ────────────────────────────────────────────────────
if [ -d "$VENV_DIR" ]; then
    echo "✔  Virtual environment found. Activating..."
else
    echo "▶  No virtual environment found. Creating one..."
    python3 -m venv "$VENV_DIR"
    echo "   Virtual environment created."
fi

# Activate venv
source "$VENV_DIR/bin/activate"

# ── 4. Install dependencies ───────────────────────────────────────────────────
if [ -f "$PROJECT_DIR/requirements.txt" ]; then
    echo "▶  Installing dependencies from requirements.txt..."
    pip install -q -r "$PROJECT_DIR/requirements.txt"
    echo "✔  Dependencies installed."
else
    echo "⚠  requirements.txt not found — installing celery and redis only..."
    pip install -q celery redis
fi

# ── 5. Start Redis ────────────────────────────────────────────────────────────
echo "▶  Starting Redis..."
if brew services list | grep -q "redis.*started"; then
    echo "✔  Redis is already running."
else
    brew services start redis
    sleep 2
    echo "   Redis started."
fi

# ── 6. Start Celery Worker ────────────────────────────────────────────────────
echo "▶  Starting Celery Worker..."
celery -A tasks worker \
    --loglevel=info \
    --logfile="$LOG_DIR/worker.log" \
    --detach \
    --pidfile="$LOG_DIR/worker.pid"
echo "   Celery Worker started  (logs → logs/worker.log)"

# ── 7. Start Celery Beat ──────────────────────────────────────────────────────
echo "▶  Starting Celery Beat..."
celery -A tasks beat \
    --loglevel=info \
    --logfile="$LOG_DIR/beat.log" \
    --detach \
    --pidfile="$LOG_DIR/beat.pid" \
    --schedule="$LOG_DIR/celerybeat-schedule"
echo "   Celery Beat  started  (logs → logs/beat.log)"

echo ""
echo "✅  All services running.  Booking will fire on your scheduled days at 7:59:30 PM PST."
echo ""
echo "   Tail logs in real-time:"
echo "     Worker:  tail -f $LOG_DIR/worker.log"
echo "     Beat:    tail -f $LOG_DIR/beat.log"
echo ""
echo "   To STOP everything run:  ./stop.sh"