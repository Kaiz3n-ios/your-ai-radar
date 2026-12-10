#!/usr/bin/env bash
# Starts the Growth Suite in the background using tmux (works on antiX SysVinit/runit!)
set -e

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$APP_DIR"

if [ ! -x ".venv/bin/python" ]; then
    echo "❌ Virtual environment not found! Run ./setup_antix.sh first."
    exit 1
fi

if tmux has-session -t airadar 2>/dev/null; then
    echo "⚠️ Bot is already running in tmux session 'airadar'!"
    echo "👉 Run: tmux attach -t airadar   (Press Ctrl+B then D to detach)"
    exit 0
fi

tmux new-session -d -s airadar "./.venv/bin/python main.py"
echo "🚀 AI Telegram Growth Suite is now running in the background!"
echo "   • Watch live logs:  tmux attach -t airadar  (Press Ctrl+B, then D to detach without stopping)"
echo "   • Stop the bot:     ./stop_bot.sh"

# Optional: pass --with-listener to also start Engine 3 (MTProto Keyword Listener)
if [ "${1:-}" = "--with-listener" ]; then
    if ! tmux has-session -t ailistener 2>/dev/null; then
        tmux new-session -d -s ailistener "./.venv/bin/python keyword_listener.py"
        echo "🎯 Keyword Listener started in session 'ailistener' (tmux attach -t ailistener)"
    fi
fi
