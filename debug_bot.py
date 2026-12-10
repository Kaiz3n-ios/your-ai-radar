#!/usr/bin/env python3
"""
🔧 debug_bot.py — why doesn't /start reply?

Uses ONLY the Python standard library: no pip install, no venv needed.
Run it from inside your repo clone, where your .env lives.

    python3 debug_bot.py                                   # diagnose
    python3 debug_bot.py --set https://name.sub.workers.dev  # register webhook
    python3 debug_bot.py --token 123:ABC https://name.sub.workers.dev

It reports:
  1. is the token still valid                        (getMe)
  2. is a webhook registered, and with what error    (getWebhookInfo)
  3. does your Worker answer /health and /vault      (plain HTTP)
  4. the exact URL to paste in your browser
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
import urllib.error
import urllib.parse
import urllib.request

API = "https://api.telegram.org"
OK, BAD, WARN, INFO = "✅", "❌", "⚠️ ", "ℹ️ "


# --------------------------------------------------------------------- helpers
def find_env() -> pathlib.Path | None:
    for base in (pathlib.Path.cwd(), pathlib.Path(__file__).resolve().parent):
        p = base / ".env"
        if p.exists():
            return p
    return None


def read_env() -> dict[str, str]:
    p = find_env()
    if not p:
        return {}
    out: dict[str, str] = {}
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def tg(token: str, method: str, params: dict | None = None) -> dict:
    url = f"{API}/bot{token}/{method}"
    if params:
        url += "?" + urllib.parse.urlencode(params)
    try:
        with urllib.request.urlopen(url, timeout=20) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        try:
            return json.loads(e.read().decode())
        except Exception:
            return {"ok": False, "description": f"HTTP {e.code}"}
    except Exception as e:
        return {"ok": False, "description": f"network: {e}"}


def http_get(url: str, timeout: float = 15.0) -> tuple[int, str]:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "airadar-debug"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read(4000).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read(2000).decode("utf-8", "replace")
    except Exception as e:
        return 0, str(e)


# --------------------------------------------------------------- worker check
def check_worker(origin: str, secret: str = "") -> int:
    print(f"\n🩺 Worker check: {origin}")
    code, body = http_get(f"{origin}/health")
    if code == 200 and '"ok": true' in body:
        print(f"{OK} /health → 200 and ok:true")
    elif code == 503:
        print(f"{BAD} /health → 503. Missing:")
        try:
            for issue in json.loads(body).get("issues", []):
                print(f"       • {issue}")
        except Exception:
            print("       " + body[:300])
    elif code == 0:
        print(f"{BAD} cannot reach the Worker: {body[:160]}")
        print("     → check the spelling; Workers are https://<name>.<subdomain>.workers.dev")
    else:
        print(f"{WARN}/health → HTTP {code}: {body[:200]}")

    code, body = http_get(f"{origin}/vault")
    print(f"{OK if code == 200 else BAD} /vault  → HTTP {code}"
          + ("" if code == 200 else "  (page not served — is worker.js the built 126 KB version?)"))

    if secret:
        print(f"\n👉 Browser URL to register the webhook (open it once):")
        print(f"   {origin}/setup-webhook?key={secret}")
    return 0


# ------------------------------------------------------------------------ main
def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("worker_origin", nargs="?", default="",
                    help="your worker URL, e.g. https://airadar-referral-bot.sub.workers.dev")
    ap.add_argument("--token", default="", help="override BOT_TOKEN from .env")
    ap.add_argument("--secret", default="", help="override WEBHOOK_SECRET from .env")
    ap.add_argument("--set", action="store_true", help="register the webhook now")
    ap.add_argument("--worker-only", action="store_true",
                    help="skip Telegram checks; only test the Worker endpoints")
    ap.add_argument("--test-dm", metavar="CHAT_ID", default="",
                    help="send a test DM to this chat id (proves outbound works)")
    args = ap.parse_args()

    env = read_env()
    token = (args.token or env.get("BOT_TOKEN", "")).strip()
    secret = (args.secret or env.get("WEBHOOK_SECRET", "")).strip()

    print("\n🔧 Telegram bot diagnostic\n" + "─" * 52)

    if args.worker_only:
        origin = (args.worker_origin or "").rstrip("/")
        if not origin:
            print(f"{BAD} --worker-only needs the worker URL")
            return 1
        return check_worker(origin, secret)

    if not token:
        print(f"{BAD} No token. Pass --token 123:ABC or put BOT_TOKEN= in .env")
        return 1

    # ---- 1. token ---------------------------------------------------------
    me = tg(token, "getMe")
    if not me.get("ok"):
        print(f"{BAD} Token rejected: {me.get('description')}")
        print("     → get the current one: @BotFather → /mybots → your bot → API Token")
        print("       or /revoke to make a new one, then update GitHub secret + Worker secret")
        return 1
    bot = me["result"]
    print(f"{OK} token valid — @{bot['username']} (id {bot['id']})")

    # ---- 1b. outbound self-test ------------------------------------------
    if args.test_dm:
        chat = args.test_dm.strip()
        print(f"\n📤 Sending a test DM to {chat} …")
        res = tg(token, "sendMessage", {
            "chat_id": chat,
            "text": "🔧 debug_bot.py test — if you can read this, the bot CAN message you.",
        })
        if res.get("ok"):
            print(f"{OK} delivered — outbound sendMessage works for this chat")
        else:
            code = res.get("error_code")
            desc = res.get("description", "?")
            print(f"{BAD} failed: {code} {desc}")
            low = str(desc).lower()
            if code == 403 and "blocked" in low:
                print("     → you BLOCKED this bot. Open the bot's profile → Unblock → retry /start.")
            elif code == 403:
                print("     → the user never pressed Start on this bot, or privacy settings block it")
            elif code == 400 and "chat not found" in low:
                print("     → wrong chat_id. Your admin id is 7641647208 (that's a USER id, not a channel)")
            elif code == 401:
                print("     → token is wrong/revoked. Copy it again: @BotFather → /mybots → API Token")
            elif code == 404:
                print("     → malformed API request (token or URL truncated) — not a bot problem")

    # ---- 2. webhook -------------------------------------------------------
    wh = tg(token, "getWebhookInfo")
    info = wh.get("result") or {}
    url = info.get("url", "")
    pending = info.get("pending_update_count", 0)
    err = info.get("last_error_message", "")

    if not url:
        print(f"{BAD} NO webhook registered — this is exactly why /start does nothing")
        print(f"     press /start and the bot stays silent: Telegram has nowhere to send it")
        if args.worker_origin:
            print(f"\n     Fix with:\n       python3 debug_bot.py --set {args.worker_origin}")
        else:
            print(f"\n     Fix with:\n       python3 debug_bot.py --set https://YOUR-WORKER.workers.dev")
    else:
        print(f"{OK} webhook registered: {url}")
        host = url.split("//")[-1].split("/")[0]
        if "workers.dev" not in url and "pages.dev" not in url:
            print(f"{INFO} hosted on {host} (not Cloudflare — intentional?)")
        if pending:
            print(f"{WARN}{pending} update(s) pending — Telegram is retrying, the Worker is not answering 'ok'")
        else:
            print(f"{OK} no pending updates (Worker is consuming them)")
        if err:
            print(f"{BAD} last delivery error: {err}")
            low = err.lower()
            if "403" in low or "forbidden" in low:
                print("     → WEBHOOK_SECRET on the Worker ≠ the secret_token Telegram stored.")
                print("       Re-run /setup-webhook?key=… (or --set) after fixing the Worker secret.")
            elif "500" in low:
                print("     → the Worker threw an error: open <worker>/health, it lists what's missing")
            elif "timeout" in low or "ssl" in low:
                print("     → Worker not responding in time; check it's deployed and not erroring")
            elif "connection" in low or "resolve" in low:
                print("     → wrong webhook URL / Worker deleted → run --set again")
        if info.get("max_connections") is not None:
            print(f"{INFO} allowed updates: {info.get('allowed_updates') or 'all'}")

    # ---- 3. worker endpoints ---------------------------------------------
    origin = (args.worker_origin or "").rstrip("/")
    if not origin and url:
        origin = "https://" + url.split("//")[-1].split("/")[0]
    if origin:
        check_worker(origin, secret)
    else:
        print(f"\n{INFO} Pass your worker URL to check it too:")
        print("     python3 debug_bot.py https://airadar-referral-bot.YOUR-SUB.workers.dev")

    # ---- 4. register ------------------------------------------------------
    if args.set:
        if not origin:
            print(f"\n{BAD} --set needs the worker URL as an argument")
            return 1
        if not secret:
            print(f"\n{BAD} --set needs WEBHOOK_SECRET (in .env or --secret)")
            return 1
        hook = f"{origin}/webhook"
        print(f"\n📡 Registering webhook → {hook}")
        res = tg(token, "setWebhook", {
            "url": hook,
            "secret_token": secret,
            "allowed_updates": json.dumps(["message", "chat_member"]),
            "drop_pending_updates": "true",
        })
        if res.get("ok"):
            print(f"{OK} {res.get('description', 'Webhook was set')}")
            print("\nNow send /start to your bot — it should reply within a second.")
        else:
            print(f"{BAD} setWebhook failed: {res.get('description')}")
            print("     Telegram only accepts HTTPS URLs on standard ports.")

    print("\n" + "─" * 52)
    print("Reminder: chat_member join tracking needs the bot to be a channel ADMIN.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
