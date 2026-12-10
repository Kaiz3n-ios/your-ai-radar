#!/usr/bin/env bash
# ==============================================================================
# Native Setup Script for antiX Linux / Debian (.deb / apt systems, no systemd!)
# ==============================================================================
set -e

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$APP_DIR"

echo "========================================================"
echo "🐧 Setting up AI Telegram Growth Suite for antiX / Debian"
echo "========================================================"

echo "[1/4] Installing required Debian packages via apt..."
sudo apt-get update
sudo apt-get install -y python3 python3-venv python3-pip tmux sqlite3 ca-certificates

echo "[2/4] Creating isolated Python virtual environment (.venv)..."
# Avoids Debian PEP-668 'externally-managed-environment' error!
if [ ! -d ".venv" ]; then
    python3 -m venv .venv
fi

echo "[3/4] Installing Python libraries inside .venv..."
./.venv/bin/pip install --upgrade pip
./.venv/bin/pip install -r requirements.txt

echo "[4/4] Checking .env configuration file..."
if [ ! -f ".env" ]; then
    cp .env.example .env
    echo "✅ Created .env from .env.example!"
else
    echo "✅ Existing .env found (kept safe)."
fi

chmod +x start_bot.sh stop_bot.sh

echo ""
echo "========================================================"
echo "🎉 DONE! Next steps on your antiX machine:"
echo "  1. Edit your config:   nano .env"
echo "  2. Test scraper live:  ./.venv/bin/python preview_live_feed.py"
echo "  3. Start 24/7 in bg:   ./start_bot.sh"
echo "  4. View live logs:     tmux attach -t airadar"
echo "  5. Stop anytime:       ./stop_bot.sh"
echo "========================================================"
