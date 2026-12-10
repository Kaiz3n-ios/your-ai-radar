"""
Serverless Cloud Runner for GitHub Actions (100% Free 24/7 Automation — No Local Internet Needed!)
---------------------------------------------------------------------------------------------------
Runs on GitHub's servers every few hours via `.github/workflows/auto_radar.yml`.
- Scrapes GitHub Trending + GitHub Search + Hacker News AI launches
- Tracks already-posted items in `data/seen_cloud.json` (committed back automatically by GitHub Action)
- Publishes fresh formatted posts + Viral Vault + Affiliate buttons straight to your Telegram Channel!
"""

import asyncio
import json
import os
from pathlib import Path
import httpx

from modules.channel_resolver import resolve_channel_http
from modules.content_engine import (
    fetch_fresh_github_ai_repos,
    fetch_github_trending,
    fetch_hackernews_ai_gems,
    format_telegram_post,
)

SEEN_FILE = Path(__file__).resolve().parent / "data" / "seen_cloud.json"


def load_seen() -> set[str]:
    if not SEEN_FILE.exists():
        return set()
    try:
        return set(json.loads(SEEN_FILE.read_text(encoding="utf-8")))
    except Exception:
        return set()


def save_seen(seen: set[str]) -> None:
    SEEN_FILE.parent.mkdir(parents=True, exist_ok=True)
    # Keep last 2,000 keys so the JSON stays tiny forever
    trimmed = sorted(seen)[-2000:]
    SEEN_FILE.write_text(json.dumps(trimmed, indent=2), encoding="utf-8")


async def send_telegram_post(
    bot_token: str,
    chat_id: str,
    html_text: str,
    repo_url: str,
    bot_username: str,
    affiliate_text: str,
    affiliate_url: str,
) -> None:
    buttons = [[{"text": "📂 Open Repo / Tool", "url": repo_url}]]
    if bot_username:
        clean_bot = bot_username.lstrip("@")
        buttons.append(
            [
                {
                    "text": "🎁 Unlock 100+ Secret AI Repos Vault (Free)",
                    "url": f"https://t.me/{clean_bot}?start=vault",
                }
            ]
        )
    if affiliate_text and affiliate_url:
        buttons.append([{"text": affiliate_text, "url": affiliate_url}])

    payload = {
        "chat_id": chat_id,
        "text": html_text,
        "parse_mode": "HTML",
        "reply_markup": {"inline_keyboard": buttons},
    }
    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    async with httpx.AsyncClient(timeout=20.0) as client:
        resp = await client.post(url, json=payload)
        resp.raise_for_status()


async def main() -> None:
    bot_token = os.getenv("BOT_TOKEN", "").strip()
    # Accepts a numeric id OR a public @username / t.me link — resolved automatically.
    channel_target = (
        os.getenv("TARGET_CHANNEL_ID", "").strip()
        or os.getenv("TARGET_CHANNEL_USERNAME", "").strip()
    )
    channel_username = os.getenv("TARGET_CHANNEL_USERNAME", "").strip()
    bot_username = os.getenv("BOT_USERNAME", "").strip()
    affiliate_text = os.getenv("AFFILIATE_BUTTON_TEXT", "").strip()
    affiliate_url = os.getenv("AFFILIATE_URL", "").strip()
    max_posts = int(os.getenv("MAX_POSTS_PER_RUN", "1") or "1")

    if not bot_token:
        raise SystemExit("Missing BOT_TOKEN in GitHub Repository Secrets!")
    if not channel_target:
        raise SystemExit(
            "Missing TARGET_CHANNEL_ID / TARGET_CHANNEL_USERNAME in repo secrets. "
            "Both accept a @public_username — no numeric id required."
        )

    try:
        channel_id = await resolve_channel_http(bot_token, channel_target)
    except RuntimeError as exc:
        raise SystemExit(f"Channel resolution failed: {exc}")
    print(f"[channel] {channel_target} -> {channel_id}")

    seen = load_seen()
    discovered = []
    for fetcher in (fetch_github_trending, fetch_fresh_github_ai_repos, fetch_hackernews_ai_gems):
        try:
            discovered.extend(await fetcher())
        except Exception as exc:
            print(f"[warn] {fetcher.__name__}: {exc}")

    posted = 0
    for item in discovered:
        if item.item_key in seen:
            continue

        html_text = format_telegram_post(item, channel_username)
        await send_telegram_post(
            bot_token=bot_token,
            chat_id=channel_id,
            html_text=html_text,
            repo_url=item.url,
            bot_username=bot_username,
            affiliate_text=affiliate_text,
            affiliate_url=affiliate_url,
        )
        seen.add(item.item_key)
        posted += 1
        print(f"[posted] {item.title} -> {channel_username}")

        if posted >= max_posts:
            break

    save_seen(seen)
    print(f"Done! Published {posted} fresh AI repo post(s).")


if __name__ == "__main__":
    asyncio.run(main())
