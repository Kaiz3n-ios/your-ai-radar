#!/usr/bin/env python3
"""
🔎 get_channel_id.py — find your Telegram channel's numeric id, no guesswork.

Three ways, easiest first:

  1) From a public channel username (fastest, no forwarding needed):
         python3 get_channel_id.py @MyAIChannel

  2) From a t.me link:
         python3 get_channel_id.py https://t.me/MyAIChannel

  3) Blind / private channel (no public username) — forward any post from the
     channel to your bot, then run:
         python3 get_channel_id.py --listen
     It waits for the forwarded message and prints the hidden `-100...` id,
     which the Bot API refuses to show any other way.

Add --write to save the found id straight into .env (updates TARGET_CHANNEL_ID).
"""

from __future__ import annotations

import argparse
import asyncio
import os
import re
import sys
from pathlib import Path

import httpx

BASE_DIR = Path(__file__).resolve().parent
ENV_PATH = BASE_DIR / ".env"
ENV_EXAMPLE = BASE_DIR / ".env.example"


def load_token(cli_token: str | None) -> str:
    if cli_token:
        return cli_token.strip()
    env_file = ENV_PATH if ENV_PATH.exists() else ENV_EXAMPLE
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            if line.strip().startswith("BOT_TOKEN="):
                token = line.split("=", 1)[1].strip().strip('"').strip("'")
                if token and "REPLACE_WITH" not in token:
                    return token
    token = os.getenv("BOT_TOKEN", "").strip()
    if not token or "REPLACE_WITH" in token:
        sys.exit(
            "❌ No BOT_TOKEN found.\n"
            "   Put it in .env (BOT_TOKEN=123:ABC...) or pass --token 123:ABC"
        )
    return token


def write_env(channel_id: int, username: str = "") -> None:
    target = ENV_PATH if ENV_PATH.exists() else ENV_EXAMPLE
    if not ENV_PATH.exists() and ENV_EXAMPLE.exists():
        ENV_PATH.write_text(ENV_EXAMPLE.read_text(encoding="utf-8"), encoding="utf-8")
        target = ENV_PATH

    text = target.read_text(encoding="utf-8")
    lines, found = [], False
    for line in text.splitlines():
        if line.strip().startswith("TARGET_CHANNEL_ID="):
            lines.append(f"TARGET_CHANNEL_ID={channel_id}")
            found = True
        elif username and line.strip().startswith("TARGET_CHANNEL_USERNAME="):
            lines.append(f"TARGET_CHANNEL_USERNAME=@{username}")
        else:
            lines.append(line)
    if not found:
        lines.append(f"TARGET_CHANNEL_ID={channel_id}")
    target.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"✅ Saved TARGET_CHANNEL_ID={channel_id} to {target}")


async def api(token: str, method: str, payload: dict | None = None) -> dict:
    url = f"https://api.telegram.org/bot{token}/{method}"
    async with httpx.AsyncClient(timeout=20.0) as client:
        resp = await client.post(url, json=payload or {})
    return resp.json()


async def from_username(token: str, target: str) -> int:
    # t.me link -> @username, keep @ for clarity
    match = re.search(r"(?:t\.me|telegram\.me|telegram\.dog)/([A-Za-z][A-Za-z0-9_]{3,})", target)
    chat_ref = f"@{match.group(1)}" if match else (target if target.startswith("@") else f"@{target}")

    data = await api(token, "getChat", {"chat_id": chat_ref})
    if not data.get("ok"):
        print(f"❌ {data.get('description', 'unknown error')}")
        print(
            "\nCommon causes:\n"
            "  • the username is misspelled (it must be public)\n"
            "  • the channel is private (no username) → use:  --listen\n"
            "  • your bot was never added to the channel\n"
        )
        sys.exit(1)

    chat = data["result"]
    cid = int(chat["id"])
    title = chat.get("title", "?")
    username = chat.get("username", "")
    print(f"✅ Channel found: {title}")
    if username:
        print(f"   @username : @{username}")
    print(f"   Numeric ID: {cid}")
    return cid


async def from_listen(token: str, timeout_seconds: int) -> tuple[int, str]:
    me = await api(token, "getMe")
    bot_name = me.get("result", {}).get("username", "your bot")
    print(
        f"\n👂 Listening for a forwarded channel post…\n\n"
        f"   1. Open your channel, tap any post → Forward → @{bot_name}\n"
        f"   2. Or send any message inside the channel itself.\n\n"
        f"   Waiting up to {timeout_seconds}s (Ctrl+C to cancel)…"
    )

    offset = 0
    elapsed = 0
    while elapsed < timeout_seconds:
        data = await api(token, "getUpdates", {"offset": offset, "timeout": 10, "allowed_updates": ["message"]})
        elapsed += 10
        for upd in data.get("result", []):
            offset = max(offset, upd["update_id"] + 1)
            msg = upd.get("message") or {}
            # 1) forwarded FROM a channel  → forward_from_chat
            fwd = msg.get("forward_from_chat") or {}
            if fwd.get("type") == "channel":
                return int(fwd["id"]), fwd.get("username", "")
            # 2) message sent INSIDE the channel (bot is admin) → sender_chat
            sender = msg.get("sender_chat") or {}
            if sender.get("type") == "channel":
                return int(sender["id"]), sender.get("username", "")
            # 3) message in chat whose id is already negative (supergroup/channel)
            chat = msg.get("chat") or {}
            if str(chat.get("id", "")).startswith("-100"):
                return int(chat["id"]), chat.get("username", "")

    print("⏳ Timed out. Nothing forwarded yet — run the command again and forward a post.")
    sys.exit(1)


def main() -> None:
    parser = argparse.ArgumentParser(description="Find your Telegram channel's numeric ID.")
    parser.add_argument("target", nargs="?", help="@username or t.me link")
    parser.add_argument("--listen", action="store_true", help="catch a forwarded channel post")
    parser.add_argument("--write", action="store_true", help="save the id into .env")
    parser.add_argument("--token", help="bot token (defaults to BOT_TOKEN in .env)")
    parser.add_argument("--timeout", type=int, default=120, help="listen timeout seconds")
    args = parser.parse_args()

    # already numeric? nothing to look up, no token needed
    if args.target and re.fullmatch(r"-?\d{5,}", args.target.strip()):
        cid = int(args.target.strip())
        print(f"✅ That is already a numeric channel id: {cid}")
        if args.write:
            write_env(cid)
        return

    token = load_token(args.token)

    if args.listen or not args.target:
        channel_id, username = asyncio.run(from_listen(token, args.timeout))
        print(f"✅ Numeric ID: {channel_id}" + (f"  (@{username})" if username else ""))
    else:
        channel_id = asyncio.run(from_username(token, args.target))
        username = (args.target.lstrip("@") if not args.target.startswith("http") else "")

    if args.write:
        write_env(channel_id, username)
    else:
        print(f"\nPaste this into .env:   TARGET_CHANNEL_ID={channel_id}")
        print("Or rerun with --write to do it automatically.")


if __name__ == "__main__":
    main()
