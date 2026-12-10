#!/usr/bin/env bash
# =============================================================================
#  set_secrets.sh — writes BOT_TOKEN + TARGET_CHANNEL_ID into .env safely
#
#  Usage:
#     ./set_secrets.sh '<bot_token>' '<channel_id>'
#     ./set_secrets.sh            # prompts, and hides what you type
#
#  What it does NOT do: echo your token, print it in shell history, or commit
#  anything. .env is excluded by .gitignore and chmod 600.
# =============================================================================
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ENV_FILE="$DIR/.env"
EXAMPLE="$DIR/.env.example"

TOKEN="${1:-}"
CHANNEL="${2:-}"

if [ -z "$TOKEN" ]; then
    read -r -s -p "Paste your BOT_TOKEN (input hidden): " TOKEN; echo
fi
if [ -z "$CHANNEL" ]; then
    read -r -p "Paste your CHANNEL_ID or @username: " CHANNEL
fi

TOKEN="$(printf '%s' "$TOKEN" | tr -d '[:space:]')"
CHANNEL="$(printf '%s' "$CHANNEL" | tr -d '[:space:]')"

# ---- validate the token shape before writing anything ----------------------
if ! printf '%s' "$TOKEN" | grep -Eq '^[0-9]{6,}:[A-Za-z0-9_-]{20,}$'; then
    echo "❌ That doesn't look like a BotFather token (expected 123456789:AAH...)."
    echo "   Get one from @BotFather -> /newbot or /token"
    exit 1
fi

if [ -z "$CHANNEL" ]; then
    echo "❌ Channel id/username is empty."
    exit 1
fi

# ---- create .env from the template if needed -------------------------------
if [ ! -f "$ENV_FILE" ]; then
    cp "$EXAMPLE" "$ENV_FILE"
    echo "→ created .env from .env.example"
fi

# ---- rewrite only the two keys, keep everything else -----------------------
BOT_ID="${TOKEN%%:*}"
tmp="$(mktemp)"
export TOKEN CHANNEL
python3 - "$ENV_FILE" "$tmp" <<'PY'
import os, sys
src, dst = sys.argv[1], sys.argv[2]
token, channel = os.environ["TOKEN"], os.environ["CHANNEL"]
want = {"BOT_TOKEN": token, "TARGET_CHANNEL_ID": channel}
seen = set()
out = []
for line in open(src, encoding="utf-8").read().splitlines():
    key = line.split("=", 1)[0].strip()
    if "=" in line and not line.strip().startswith("#") and key in want:
        out.append(f"{key}={want[key]}")
        seen.add(key)
    else:
        out.append(line)
for key, val in want.items():
    if key not in seen:
        out.append(f"{key}={val}")
open(dst, "w", encoding="utf-8").write("\n".join(out) + "\n")
PY
mv "$tmp" "$ENV_FILE"
chmod 600 "$ENV_FILE"

# ---- masked confirmation ---------------------------------------------------
echo ""
echo "✅ Written to $ENV_FILE (chmod 600, git-ignored)"
echo "   BOT_TOKEN          = ${BOT_ID}:••••••••••••••••••••  (id ${BOT_ID})"
echo "   TARGET_CHANNEL_ID  = ${CHANNEL}"
echo ""
echo "Verify it works:"
echo "   python3 preview_live_feed.py                     # confirms scraping works"
echo "   python3 get_channel_id.py @YourChannel --write    # if you ever need the id again"
echo ""
echo "⚠️  If you ever pasted this token into a chat, revoke it afterwards in"
echo "    @BotFather -> /revoke and rerun this script. Rotating is free and instant."
