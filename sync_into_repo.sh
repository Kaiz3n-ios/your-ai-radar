#!/usr/bin/env bash
# =============================================================================
#  sync_into_repo.sh — copy the latest suite into your existing clone, safely.
#
#  Usage (from inside your git clone):
#     cd ~/your-ai-radar
#     /path/to/ai-telegram-growth-suite/sync_into_repo.sh /path/to/ai-telegram-growth-suite
#
#  Or run it from the suite folder and pass your clone:
#     ./sync_into_repo.sh ~/your-ai-radar
#
#  It NEVER copies: .env, .venv, data/, __pycache__, *.db, *.session
#  Those are what turn a push into a leaked credential.
# =============================================================================
set -euo pipefail

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
A="${1:-}"; B="${2:-}"

if [ -z "$A" ]; then
    echo "Usage: $0 <source-suite-dir> [target-clone-dir]"
    echo "       (target defaults to the current directory)"
    exit 1
fi

if [ -d "$A/.git" ] && [ -n "${B:-}" ]; then
    SRC="$(cd "$B" && pwd)"; DST="$(cd "$A" && pwd)"
else
    SRC="$(cd "$A" && pwd)"
    DST="$(cd "${B:-$PWD}" && pwd)"
fi

if [ ! -f "$SRC/requirements.txt" ]; then
    echo "❌ $SRC doesn't look like the suite (no requirements.txt)"
    exit 1
fi
if [ ! -d "$DST/.git" ]; then
    echo "❌ $DST is not a git repository."
    echo "   Run this from inside your clone, or: git clone <url> && cd <repo>"
    exit 1
fi

echo "📦 source : $SRC"
echo "🎯 target : $DST"
echo ""

# Show what will change before touching anything
echo "Changes that will be applied:"
diff -rq "$SRC" "$DST" \
  --exclude=.git --exclude=.env --exclude=.venv --exclude=data \
  --exclude=__pycache__ --exclude='*.db' --exclude='*.session' 2>/dev/null \
  | sed 's/^/  /' | head -40 || true
echo ""

read -r -p "Copy the files across now? [y/N] " go
case "$go" in
    [yY]*) ;;
    *) echo "Aborted — nothing changed."; exit 0 ;;
esac

# tar stream keeps dotfiles while excluding secrets
tar -C "$SRC" \
    --exclude='./.env' --exclude='./.venv' --exclude='./venv' \
    --exclude='./data' --exclude='__pycache__' --exclude='*.pyc' \
    --exclude='*.db' --exclude='*.session' --exclude='./.git' \
    -cf - . | tar -C "$DST" -xf -

chmod +x "$DST"/*.sh 2>/dev/null || true

echo "✅ Files copied (no .env, no venv, no database)."
echo ""
echo "Next:"
echo "  cd $DST"
echo "  ./preflight.sh                  # blocks accidental token commits"
echo "  git status --short              # eyeball it"
echo "  git add -A && git commit -m \"sync latest AI Radar suite\" && git push"
