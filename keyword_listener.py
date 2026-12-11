"""
Engine 3: Safe, Single-Account MTProto Keyword Opportunity Listener (100% Free)
-------------------------------------------------------------------------------
Unlike spammy "adder" bots that get banned, this script is strictly READ-ONLY.
It listens to public AI / Python / Dev groups for high-intent questions like:
  - "anyone know a free repo for..."
  - "open source alternative to..."
  - "best local llm tool..."

When someone asks, it privately alerts YOUR Saved Messages (or Admin ID) with a
direct clickable link to their message so you can reply naturally as a helpful
builder (with your AI channel sitting right in your Telegram Bio!).
"""

import asyncio
import html
import logging
import sys
from telethon import TelegramClient, events

from config import settings

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("keyword_listener")


async def run_keyword_listener() -> int:
    """Returns a process exit code: 2 = not configured, 0 = ran and disconnected."""
    if not settings.tg_api_id or not settings.tg_api_hash:
        logger.error(
            "Missing TG_API_ID or TG_API_HASH in .env! "
            "Get them free in 30 seconds at https://my.telegram.org"
        )
        return 2  # a supervisor must see this as a failure, not a clean exit

    if not settings.watch_groups:
        logger.error("WATCH_GROUPS is empty in .env! Add public @usernames to monitor.")
        return 2

    session_file = str(settings.db_path.parent / "listener_account")
    client = TelegramClient(session_file, settings.tg_api_id, settings.tg_api_hash)

    await client.start()
    me = await client.get_me()
    logger.info(
        "Connected safely as @%s | Watching %d public groups for %d intent phrases...",
        me.username or me.first_name,
        len(settings.watch_groups),
        len(settings.watch_keywords),
    )

    @client.on(events.NewMessage(chats=settings.watch_groups))
    async def handler(event: events.NewMessage.Event) -> None:
        raw_text = event.raw_text or ""
        if len(raw_text) < 12 or len(raw_text) > 800:
            return

        lowered = raw_text.lower()
        matched_kw = next((kw for kw in settings.watch_keywords if kw in lowered), None)
        if not matched_kw:
            return

        chat = await event.get_chat()
        sender = await event.get_sender()
        if getattr(sender, "bot", False):
            return

        chat_username = getattr(chat, "username", None)
        chat_title = getattr(chat, "title", "Public Group")
        msg_link = (
            f"https://t.me/{chat_username}/{event.id}"
            if chat_username
            else "Private/No-username link"
        )

        snippet = html.escape(raw_text[:350])
        alert_html = (
            f"🎯 <b>NICHE LEAD DETECTED!</b>\n\n"
            f"🏷 <b>Matched Keyword:</b> <code>{html.escape(matched_kw)}</code>\n"
            f"💬 <b>Group:</b> {html.escape(chat_title)}\n"
            f"📝 <b>Message:</b>\n<i>\"{snippet}\"</i>\n\n"
            f"👉 <a href=\"{msg_link}\">Jump to Message &amp; Help Them</a>\n"
            f"💡 <i>Pro tip: Put {html.escape(settings.target_channel_username)} in your Telegram Bio before replying!</i>"
        )

        # Send alert to your personal "Saved Messages" ("me") — 100% free & zero rate-limit risk
        await client.send_message("me", alert_html, parse_mode="html", link_preview=False)
        logger.info("Sent keyword alert [%s] from @%s", matched_kw, chat_username)

    await client.run_until_disconnected()
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(run_keyword_listener()))
