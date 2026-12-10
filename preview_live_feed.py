"""
Zero-Key Live Preview Script!
Run `python preview_live_feed.py` BEFORE setting up Telegram keys to see
actual live AI repositories & Show HN tools formatted into ready-to-post Telegram cards.
"""

import asyncio

from config import settings
from modules.content_engine import (
    fetch_fresh_github_ai_repos,
    fetch_github_trending,
    fetch_hackernews_ai_gems,
    format_telegram_post,
)


async def run_preview() -> None:
    print("=" * 65)
    print("🚀 LIVE PREVIEW: SCRAPING REAL GITHUB TRENDING & HACKER NEWS AI GEMS")
    print("=" * 65)

    trending = await fetch_github_trending(limit=3)
    fresh = await fetch_fresh_github_ai_repos(limit=2)
    hn = await fetch_hackernews_ai_gems(limit=2)

    all_items = trending + fresh + hn
    if not all_items:
        print("No items returned right now.")
        return

    # Use the channel from .env so the preview matches what will actually post
    channel = settings.target_channel_username or (
        "@" + settings.target_channel_raw.lstrip("@") if settings.target_channel_raw else "@YourAIChannel"
    )
    if not channel.startswith("@"):
        channel = "@" + channel
    print(f"\nPosting as: {channel}   (change TARGET_CHANNEL_USERNAME in .env)\n")

    for idx, item in enumerate(all_items[:5], start=1):
        print(f"\n--- [ POST #{idx} | Source: {item.source} ] ---")
        print(format_telegram_post(item, channel))
        print("-" * 65)


if __name__ == "__main__":
    asyncio.run(run_preview())
