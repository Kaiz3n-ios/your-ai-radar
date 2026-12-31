import html
from urllib.parse import quote

from aiogram import Bot, Dispatcher, F, Router
from aiogram.enums import ParseMode
from aiogram.filters import Command, CommandStart
from aiogram.types import (
    CallbackQuery,
    ChatMemberUpdated,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

from config import settings
from modules.channel_resolver import channel_cache
from modules.database import Database


async def ensure_channel_id(bot: Bot) -> int:
    """Resolve @username / t.me link / numeric id into the numeric channel id (cached)."""
    if settings.target_channel_id:
        channel_cache.set(settings.target_channel_id)
        return settings.target_channel_id
    resolved = await channel_cache.get(bot, settings.channel_target)
    settings.target_channel_id = resolved
    return resolved


def build_post_keyboard(repo_url: str, bot_username: str = "", share_target: str = "") -> InlineKeyboardMarkup:
    """
    Builds inline buttons under every channel post:
    1. Direct link to the GitHub Repo / AI Tool
    2. Share button (targets the channel/post URL when provided so forwards grow subscribers)
    3. Viral Vault Hook (drives channel readers into the Referral Bot!)
    4. Optional Monetization / Affiliate CTA button
    """
    # Telegram invite links contain "+", which decodes as a SPACE inside a query
    # string, so the shared link arrived broken. Encode it.
    target = share_target or repo_url
    share_url = "https://t.me/share/url?url=" + quote(target, safe="")
    rows = [
        [InlineKeyboardButton(text="📂 Open Repo / Tool", url=repo_url)],
        [InlineKeyboardButton(text="📤 Share", url=share_url)],
    ]
    if bot_username:
        rows.append(
            [
                InlineKeyboardButton(
                    text="🎁 Unlock 100+ Secret AI Repos Vault (Free)",
                    url=f"https://t.me/{bot_username}?start=vault",
                )
            ]
        )
    if settings.affiliate_enabled:
        rows.append(
            [
                InlineKeyboardButton(
                    text=settings.affiliate_button_text,
                    url=settings.affiliate_url,
                )
            ]
        )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def create_bot_router(db: Database) -> Router:
    router = Router()

    async def _ensure_user_invite_link(bot: Bot, user_id: int, first_name: str, username: str) -> str:
        user = db.upsert_user(user_id, username, first_name)
        if user.get("invite_link"):
            return user["invite_link"]

        # Generate a unique, tracked Telegram Channel invite link for this specific user!
        channel_id = await ensure_channel_id(bot)
        invite_obj = await bot.create_chat_invite_link(
            chat_id=channel_id,
            name=f"ref_{user_id}",
            creates_join_request=False,
        )
        db.save_invite_link(user_id, invite_obj.invite_link)
        return invite_obj.invite_link

    @router.message(CommandStart())
    async def cmd_start(message: Message, bot: Bot) -> None:
        user = message.from_user
        if not user:
            return

        db_user = db.upsert_user(user.id, user.username, user.first_name)
        count = db_user["invites_count"]
        needed = settings.required_invites

        try:
            invite_link = await _ensure_user_invite_link(
                bot, user.id, user.first_name or "Builder", user.username or ""
            )
        except Exception as exc:
            invite_link = (
                f"⚠️ Bot needs Admin ('Invite Users via Link') in {settings.target_channel_username} "
                f"to generate links. ({exc})"
            )

        progress_bar = "🟩" * min(count, needed) + "⬜" * max(needed - count, 0)

        text = (
            f"👋 <b>Welcome, {html.escape(user.first_name or 'Builder')}!</b>\n\n"
            f"Want instant access to <b>{html.escape(settings.vault_reward_title)}</b>?\n"
            f"<i>(Includes curated local LLMs, free API providers, agent templates &amp; system prompts)</i>\n\n"
            f"🎯 <b>Your Mission:</b> Share your unique channel link below with <b>{needed} dev/AI friends</b>.\n\n"
            f"🔗 <b>Your Personal Invite Link:</b>\n<code>{html.escape(invite_link)}</code>\n\n"
            f"📊 <b>Progress:</b> {progress_bar} (<b>{count}/{needed}</b> joined)\n\n"
            f"Use /stats to check progress or /leaderboard to see top contributors!"
        )

        # Encode the invite link: t.me/+hash contains "+", which a query string
        # decodes as a space, so the friend landed on a broken URL.
        share_url = (
            "https://t.me/share/url?url=" + quote(invite_link, safe="")
            + "&text=" + quote(
                "Found a sick Telegram channel dropping daily free AI GitHub "
                "repos & dev tools 🔥", safe=""
            )
        )

        kb_rows = [
            [InlineKeyboardButton(text="🚀 Share Link With Friends (1-Tap)", url=share_url)],
            [InlineKeyboardButton(text="📢 Open Main AI Channel", url=settings.channel_link)],
        ]
        if count >= needed:
            kb_rows.insert(
                0,
                [InlineKeyboardButton(text="🔓 OPEN YOUR UNLOCKED AI VAULT", url=settings.vault_reward_url)],
            )

        await message.answer(
            text,
            parse_mode=ParseMode.HTML,
            reply_markup=InlineKeyboardMarkup(inline_keyboard=kb_rows),
            disable_web_page_preview=True,
        )

    @router.message(Command("stats"))
    async def cmd_stats(message: Message) -> None:
        if not message.from_user:
            return
        user = db.upsert_user(
            message.from_user.id, message.from_user.username, message.from_user.first_name
        )
        count = user["invites_count"]
        needed = settings.required_invites
        unlocked = count >= needed

        status_line = (
            f"✅ <b>UNLOCKED!</b> <a href=\"{html.escape(settings.vault_reward_url)}\">Click here to open {html.escape(settings.vault_reward_title)}</a>"
            if unlocked
            else f"🔒 Invite <b>{needed - count}</b> more friend(s) to unlock the Vault!"
        )

        await message.answer(
            f"📊 <b>Your Referral Stats</b>\n\n"
            f"• Verified Invites: <b>{count}</b>\n"
            f"• Personal Link: <code>{html.escape(user.get('invite_link') or 'Run /start first')}</code>\n\n"
            f"{status_line}",
            parse_mode=ParseMode.HTML,
            disable_web_page_preview=True,
        )

    @router.message(Command("leaderboard"))
    async def cmd_leaderboard(message: Message) -> None:
        leaders = db.get_leaderboard(10)
        if not leaders:
            await message.answer("🏆 No referrals recorded yet — run /start and claim #1!")
            return

        medals = ["🥇", "🥈", "🥉"]
        lines = ["🏆 <b>Top Community Builders</b>\n"]
        for idx, row in enumerate(leaders):
            prefix = medals[idx] if idx < 3 else f"<b>#{idx + 1}</b>"
            name = html.escape(row["first_name"] or row["username"] or "Anon")
            lines.append(f"{prefix} {name} — <b>{row['invites_count']}</b> invites")

        await message.answer("\n".join(lines), parse_mode=ParseMode.HTML)

    # --- Automatic Channel Join Tracking Event ---
    @router.chat_member()
    async def on_channel_member_join(event: ChatMemberUpdated, bot: Bot) -> None:
        """
        Fires automatically whenever someone joins TARGET_CHANNEL_ID via a tracked invite link!
        """
        channel_id = settings.target_channel_id or await ensure_channel_id(bot)
        if event.chat.id != channel_id:
            return

        old_status = event.old_chat_member.status
        new_status = event.new_chat_member.status
        if old_status in ("left", "kicked") and new_status in ("member", "administrator"):
            if not event.invite_link:
                return

            used_link = event.invite_link.invite_link
            referrer = db.get_user_by_invite_link(used_link)
            if not referrer:
                return

            invited_user = event.new_chat_member.user
            if invited_user.is_bot:
                return

            new_count = db.record_referral(invited_user.id, referrer["user_id"])
            if new_count is None:
                return

            needed = settings.required_invites
            referrer_id = referrer["user_id"]

            try:
                if new_count >= needed and not referrer["vault_unlocked"]:
                    db.mark_vault_unlocked(referrer_id)
                    await bot.send_message(
                        referrer_id,
                        f"🎉 <b>BOOM! Goal Reached ({new_count}/{needed} invites)!</b>\n\n"
                        f"You just unlocked <b>{html.escape(settings.vault_reward_title)}</b>:\n"
                        f"👉 <a href=\"{html.escape(settings.vault_reward_url)}\">Open Your Secret Vault Now</a>",
                        parse_mode=ParseMode.HTML,
                    )
                else:
                    remaining = max(needed - new_count, 0)
                    await bot.send_message(
                        referrer_id,
                        f"🙌 Someone just joined via your link! "
                        f"Progress: <b>{new_count}/{needed}</b> ({remaining} left to unlock the Vault).",
                        parse_mode=ParseMode.HTML,
                    )
            except Exception:
                pass

    # --- Admin 1-Click Approval Callbacks for Auto-Scraped Repos ---
    @router.callback_query(F.data.startswith("draft:"))
    async def on_draft_action(callback: CallbackQuery, bot: Bot) -> None:
        if not callback.from_user or callback.from_user.id != settings.admin_user_id:
            await callback.answer("Admin only.", show_alert=True)
            return

        _, action, raw_id = callback.data.split(":")
        draft_id = int(raw_id)
        draft = db.get_draft(draft_id)
        if not draft:
            await callback.answer("Draft not found.", show_alert=True)
            return

        if action == "approve":
            me = await bot.get_me()
            kb = build_post_keyboard(draft["repo_url"], bot_username=me.username or "")
            channel_id = settings.target_channel_id or await ensure_channel_id(bot)
            await bot.send_message(
                chat_id=channel_id,
                text=draft["html_text"],
                parse_mode=ParseMode.HTML,
                reply_markup=kb,
                disable_web_page_preview=False,
            )
            db.update_draft_status(draft_id, "published")
            await callback.message.edit_reply_markup(reply_markup=None)
            await callback.answer("✅ Published to your channel!")
        elif action == "skip":
            db.update_draft_status(draft_id, "skipped")
            await callback.message.edit_reply_markup(reply_markup=None)
            await callback.answer("🗑 Skipped.")

    return router
