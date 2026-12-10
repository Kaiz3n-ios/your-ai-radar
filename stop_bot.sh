#!/usr/bin/env bash
# Cleanly stops background tmux sessions on antiX Linux
stopped=0

if tmux has-session -t airadar 2>/dev/null; then
    tmux kill-session -t airadar
    echo "🛑 Stopped main bot session (airadar)."
    stopped=1
fi

if tmux has-session -t ailistener 2>/dev/null; then
    tmux kill-session -t ailistener
    echo "🛑 Stopped keyword listener session (ailistener)."
    stopped=1
fi

if [ "$stopped" -eq 0 ]; then
    echo "ℹ️ No running bot sessions found."
fi
