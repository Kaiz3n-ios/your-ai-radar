"""
Main Orchestrator: Runs BOTH:
  1. Engine 1: Scheduled GitHub Trending + HackerNews AI Repo Radar
  2. Engine 2: Viral Referral & Secret Vault Gatekeeper Bot
"""

import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.filters import Command
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, Message
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from config import settings
from modules.content_engine import (
    fetch_fresh_github_ai_repos,
    fetch_github_trending,
    fetch_hackernews_ai_gems,
    format_telegram_post,
)
from modules.database import Database
from modules.referral_bot import build_post_keyboard, create_bot_router, ensure_channel_id

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("ai_growth_suite")


async def scan_and_dispatch(bot: Bot, db: Database, max_new_posts: int = 3) -> int:
    """
    Fetches hot AI GitHub repos & Show HN launches, filters duplicates,
    and either sends 1-click approval drafts to Admin DM or auto-publishes.
    """
    logger.info("Scanning GitHub Trending, GitHub API & HackerNews for fresh AI repos...")
    discovered = []
    for fetcher in (fetch_github_trending, fetch_fresh_github_ai_repos, fetch_hackernews_ai_gems):
        try:
            batch = await fetcher()
            discovered.extend(batch)
        except Exception as exc:
            logger.warning("Fetcher %s encountered an error: %s", fetcher.__name__, exc)

    me = await bot.get_me()
    dispatched = 0

    for item in discovered:
        if db.is_seen(item.item_key):
            continue

        db.mark_seen(item.item_key, item.source, item.title, item.url)
        post_html = format_telegram_post(item, settings.target_channel_username)

        if settings.approval_mode and settings.admin_user_id:
            draft_id = db.create_draft(item.item_key, post_html, item.url)
            approval_kb = InlineKeyboardMarkup(
                inline_keyboard=[
                    [
                        InlineKeyboardButton(
                            text="✅ Approve & Post to Channel",
                            callback_data=f"draft:approve:{draft_id}",
                        ),
                        InlineKeyboardButton(
                            text="🗑 Skip",
                            callback_data=f"draft:skip:{draft_id}",
                        ),
                    ]
                ]
            )
            await bot.send_message(
                chat_id=settings.admin_user_id,
                text=f"📝 <b>NEW DRAFT READY FOR {settings.target_channel_username}:</b>\n\n{post_html}",
                parse_mode=ParseMode.HTML,
                reply_markup=approval_kb,
                disable_web_page_preview=True,
            )
        else:
            kb = build_post_keyboard(item.url, bot_username=me.username or "")
            await bot.send_message(
                chat_id=settings.target_channel_id or settings.channel_target,
                text=post_html,
                parse_mode=ParseMode.HTML,
                reply_markup=kb,
            )

        dispatched += 1
        if dispatched >= max_new_posts:
            break

    logger.info("Scan finished. Dispatched %d fresh items.", dispatched)
    return dispatched


async def main() -> None:
    if not settings.bot_token or "REPLACE_WITH" in settings.bot_token:
        logger.error(
            "Please copy .env.example to .env and paste your free BOT_TOKEN from @BotFather!"
        )
        return

    db = Database(settings.db_path)
    bot = Bot(token=settings.bot_token)
    dp = Dispatcher()

    # Resolve @username / t.me link -> numeric channel id once at startup,
    # so you never have to look up -100... by hand.
    try:
        resolved = await ensure_channel_id(bot)
        logger.info("Target channel resolved: %s -> %s", settings.channel_target, resolved)
    except Exception as exc:
        logger.error("Could not resolve channel %r: %s", settings.channel_target, exc)
        logger.error("Fix TARGET_CHANNEL_ID in .env (use @YourChannel) or run: python3 get_channel_id.py @YourChannel")
        return

    router = create_bot_router(db)

    # Admin manual trigger command: /scan
    @router.message(Command("scan"))
    async def cmd_manual_scan(message: Message) -> None:
        if not message.from_user or message.from_user.id != settings.admin_user_id:
            await message.answer("⛔ Only the channel admin can trigger /scan.")
            return
        await message.answer("🔍 Scanning GitHub & Hacker News for fresh AI repos right now...")
        count = await scan_and_dispatch(bot, db, max_new_posts=3)
        await message.answer(f"✅ Done! Found and queued <b>{count}</b> new post(s).", parse_mode=ParseMode.HTML)

    dp.include_router(router)

    scheduler = AsyncIOScheduler()
    scheduler.add_job(
        scan_and_dispatch,
        "interval",
        hours=settings.scan_interval_hours,
        args=[bot, db, 2],
        id="auto_repo_radar",
    )
    scheduler.start()
    logger.info(
        "AI Growth Suite running! Auto-scan every %d hours | Approval mode: %s",
        settings.scan_interval_hours,
        settings.approval_mode,
    )

    # Listen for messages, callbacks, AND chat_member join events for referral tracking!
    await dp.start_polling(
        bot,
        allowed_updates=["message", "callback_query", "chat_member"],
    )


if __name__ == "__main__":
    # Answer --help/--version BEFORE loading .env or touching the network, so a
    # dead token can never turn `main.py --help` into a TelegramUnauthorizedError.
    import sys as _sys

    _args = _sys.argv[1:]
    if any(a in ("-h", "--help") for a in _args):
        print(
            "usage: main.py\n\n"
            "  Runs the Telegram bot (Engines 1 & 2) in the foreground.\n"
            "  Configure with .env (see .env.example) or run ./set_secrets.sh.\n\n"
            "  airadar start|stop|status|logs|doctor   manage it as a service\n"
            "  python3 verify_setup.py                full offline check\n"
            "  python3 cloud_runner.py --dry-run      one-shot radar, no posting\n"
        )
        _sys.exit(0)
    if "--version" in _args:
        from pathlib import Path as _P

        print(_P(__file__).with_name("VERSION").read_text(encoding="utf-8").strip())
        _sys.exit(0)

    asyncio.run(main())
