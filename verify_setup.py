#!/usr/bin/env python3
"""
✅ verify_setup.py — proves your token + channel actually work, before you deploy.

Checks, in order:
  1. .env exists and has no leftover placeholders
  2. BOT_TOKEN is valid              -> getMe
  3. Channel resolves                -> getChat  (@username, t.me link or -100…)
  4. Bot is a channel ADMIN          -> getChatMember  (+ can_post_messages / can_invite_users)
  5. Cloud webhook status            -> getWebhookInfo
  6. Local extras (admin id, vault URL, invite count)

Run:  python3 verify_setup.py
Exit code 0 = everything needed for Engine 1 + Engine 2 is ready.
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

API = "https://api.telegram.org"
OK, BAD, WARN, INFO = "✅", "❌", "⚠️ ", "ℹ️ "

problems: list[str] = []
warnings: list[str] = []


def write_env_updates(updates: dict[str, str]) -> None:
    """Apply non-secret fixes to .env, keeping comments and order intact."""
    lines = ENV_PATH.read_text(encoding="utf-8").splitlines()
    out, done = [], set()
    for line in lines:
        stripped = line.strip()
        if "=" in stripped and not stripped.startswith("#"):
            key = stripped.split("=", 1)[0].strip()
            if key in updates:
                out.append(f"{key}={updates[key]}")
                done.add(key)
                continue
        out.append(line)
    for key, val in updates.items():
        if key not in done:
            out.append(f"{key}={val}")
    ENV_PATH.write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"\n📝 Updated .env: {', '.join(sorted(updates))}")


def read_env() -> dict[str, str]:
    if not ENV_PATH.exists():
        print(f"{BAD} No .env found at {ENV_PATH}")
        print("    Fix: ./set_secrets.sh '<token>' '<channel_id>'")
        sys.exit(1)
    data: dict[str, str] = {}
    for line in ENV_PATH.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        data[key.strip()] = val.strip().strip('"').strip("'")
    return data


async def call(client: httpx.AsyncClient, token: str, method: str, payload: dict | None = None) -> dict:
    resp = await client.post(f"{API}/bot{token}/{method}", json=payload or {})
    try:
        return resp.json()
    except Exception:
        return {"ok": False, "description": f"HTTP {resp.status_code}"}


async def main() -> int:
    parser = argparse.ArgumentParser(description="Verify the AI Radar token/channel setup.")
    parser.add_argument("--fix", action="store_true",
                        help="auto-fill channel username, bot username and admin id in .env")
    args = parser.parse_args()

    env = read_env()
    fixes: dict[str, str] = {}
    token = env.get("BOT_TOKEN", "")
    channel_raw = (env.get("TARGET_CHANNEL_ID", "") or env.get("TARGET_CHANNEL_USERNAME", "")).strip()

    print("\n🔍 Verifying AI Radar setup\n" + "─" * 46)

    # ---- 1. placeholders ---------------------------------------------------
    placeholders = [
        k for k, v in env.items()
        if v and ("REPLACE_WITH" in v or v in {"123456789", "-1001234567890", "@YourAIChannel"})
    ]
    if placeholders:
        for k in placeholders:
            warnings.append(f"{k} still holds the example value")
            print(f"{WARN}{k} still holds the example value")
    else:
        print(f"{OK} .env has no leftover placeholders")

    if not token or "REPLACE_WITH" in token:
        print(f"{BAD} BOT_TOKEN missing or placeholder")
        print("\n🛑 Add your token first:  ./set_secrets.sh '<token>' '<channel>'")
        return 1

    # ---- 2. getMe ----------------------------------------------------------
    async with httpx.AsyncClient(timeout=20.0) as client:
        me = await call(client, token, "getMe")
        if not me.get("ok"):
            print(f"{BAD} BOT_TOKEN rejected: {me.get('description', 'unknown')}")
            print("    → Tokens look like 8123456789:AAH…; get a fresh one from @BotFather (/token)")
            return 1
        bot = me["result"]
        print(f"{OK} Token valid — bot is @{bot['username']} (id {bot['id']})")
        if env.get("BOT_USERNAME", "").strip() in ("", "YourAiRadarBot", "REPLACE_WITH_YOUR_BOTFATHER_TOKEN"):
            fixes["BOT_USERNAME"] = bot["username"]

        # ---- 3. channel resolution ----------------------------------------
        if not channel_raw:
            print(f"{BAD} TARGET_CHANNEL_ID / TARGET_CHANNEL_USERNAME is empty")
            return 1

        target = channel_raw if channel_raw.startswith("-") else (
            "@" + channel_raw.split("/")[-1].lstrip("@") if "/" in channel_raw
            else "@" + channel_raw.lstrip("@")
        )
        chat_res = await call(client, token, "getChat", {"chat_id": target})
        if not chat_res.get("ok"):
            print(f"{BAD} Channel '{channel_raw}' not reachable: {chat_res.get('description', '?')}")
            print("    → must be a PUBLIC channel with a username, and the bot must be added to it")
            problems.append("channel not reachable")
            channel_id = None
        else:
            chat = chat_res["result"]
            channel_id = chat["id"]
            print(f"{OK} Channel: {chat.get('title', '?')}  (id {channel_id}"
                  f"{', @' + chat['username'] if chat.get('username') else ''})")
            uname = chat.get("username")
            current = env.get("TARGET_CHANNEL_USERNAME", "").strip()
            if uname and current in ("", "@YourAIChannel"):
                fixes["TARGET_CHANNEL_USERNAME"] = "@" + uname
            if not chat.get("username"):
                warnings.append("channel is PRIVATE — referral links still work, but no public @username")

        # ---- 4. admin rights ---------------------------------------------
        if channel_id is not None:
            mem = await call(client, token, "getChatMember",
                             {"chat_id": channel_id, "user_id": bot["id"]})
            if not mem.get("ok"):
                print(f"{BAD} Could not read bot membership: {mem.get('description', '?')}")
                problems.append("membership unknown")
            else:
                member = mem["result"]
                status = member.get("status")
                if status not in ("administrator", "creator"):
                    print(f"{BAD} Bot is '{status}', not an admin → invites and posts will fail")
                    print("    → Channel → Administrators → Add Admin → your bot")
                    problems.append("bot not admin")
                else:
                    can_post = member.get("can_post_messages", status == "creator")
                    can_invite = member.get("can_invite_users", status == "creator")
                    print(f"{OK if can_post else BAD} Permission 'post messages'      : {can_post}")
                    print(f"{OK if can_invite else BAD} Permission 'invite users via link': {can_invite}")
                    if not can_post:
                        problems.append("cannot post")
                    if not can_invite:
                        problems.append("cannot invite")

        # ---- 4b. admin id from any DM the bot has received ----------------
        if env.get("ADMIN_USER_ID", "").strip() in ("", "123456789"):
            ups = await call(client, token, "getUpdates", {"limit": 100})
            for u in ups.get("result", []):
                msg = u.get("message") or {}
                chat = msg.get("chat") or {}
                frm = msg.get("from") or {}
                if chat.get("type") == "private" and frm.get("id") and not frm.get("is_bot"):
                    fixes["ADMIN_USER_ID"] = str(frm["id"])
                    print(f"{OK} Found your admin id from a DM: {frm['id']} ({frm.get('first_name','')})")
                    break
            else:
                print(f"{INFO} No DM found yet — send /start to @{bot['username']} and rerun with --fix")
                warnings.append("ADMIN_USER_ID unknown: message your bot, then rerun --fix")

        # ---- 5. webhook (cloud bot) ---------------------------------------
        wh = await call(client, token, "getWebhookInfo")
        if wh.get("ok"):
            info = wh["result"]
            if info.get("url"):
                print(f"{OK} Cloud webhook set → {info['url']}")
                print(f"    {'pending updates: ' + str(info.get('pending_update_count', 0))}")
            else:
                print(f"{INFO} No webhook set — fine if you only run locally (airadar start)")
                print("     For ChatMember join tracking in the cloud, deploy the Worker,")
                print("     then open /setup-webhook?key=YOUR_SECRET")

    # ---- 6. local extras ---------------------------------------------------
    print("─" * 46)
    admin_id = env.get("ADMIN_USER_ID", "")
    if not admin_id or admin_id == "123456789" or not admin_id.isdigit():
        warnings.append("ADMIN_USER_ID not set → /scan and approval DMs disabled")
        print(f"{WARN}ADMIN_USER_ID not set (/scan + 1-click approvals disabled)")
    else:
        print(f"{OK} ADMIN_USER_ID = {admin_id}")

    vault = env.get("VAULT_REWARD_URL", "")
    if not vault or "example.com" in vault or "github.com/trending" in vault:
        warnings.append("VAULT_REWARD_URL still generic")
        print(f"{WARN}VAULT_REWARD_URL is generic — point it at your hosted vault/index.html")
    else:
        print(f"{OK} Vault reward → {vault}")

    needed = env.get("REQUIRED_INVITES_FOR_VAULT", "3")
    print(f"{OK} Referrals required to unlock: {needed}")

    if args.fix:
        if fixes:
            write_env_updates(fixes)
            env.update(fixes)
        else:
            print("\n📝 Nothing auto-fixable left — .env already correct.")

    # ---- verdict -----------------------------------------------------------
    print("─" * 46)
    if problems:
        print(f"🛑 {len(problems)} blocking issue(s): {', '.join(problems)}")
        print("   Fix those, then rerun: python3 verify_setup.py")
        return 1

    print("🚀 Engine 1 + Engine 2 are ready.")
    if warnings:
        print(f"   {len(warnings)} non-blocking warning(s) — see above.")
    print("\nNext steps:")
    print("  Local run      : airadar start      (or: python3 main.py)")
    print("  Scraper test   : airadar preview")
    print("  24/7 in cloud  : airadar cloud")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
