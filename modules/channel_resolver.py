"""
Channel resolver
----------------
You should never be forced to hunt down a numeric `-100...` channel id.
This module accepts ANY of these forms and returns the real numeric id:

    -1001234567890      (numeric id, used as-is)
    @MyAIChannel        (public channel username -> resolved through the Bot API)
    MyAIChannel         (@ is optional)
    https://t.me/MyAIChannel   (t.me link -> username extracted)

It works two ways:
    * `resolve_channel_http()`  - no aiogram needed (used by cloud_runner.py + get_channel_id.py)
    * `resolve_channel_aiogram()` - cached, used at bot startup

Telegram's Bot API happily accepts `@username` as `chat_id` for public channels,
but join tracking (`chat_member`) compares numeric ids, so we resolve once and cache.
"""

from __future__ import annotations

import re

import httpx

API_ROOT = "https://api.telegram.org"


def normalize_target(value: str | int | None) -> str:
    """Turn any user-entered form into either a numeric id string or '@username'."""
    if value is None:
        return ""
    text = str(value).strip().replace(" ", "")
    if not text:
        return ""

    # https://t.me/MyChannel  or  t.me/MyChannel/123  or  telegram.me/MyChannel
    match = re.search(r"(?:t(?:elegram)?\.me|telegram\.dog)/([A-Za-z][A-Za-z0-9_]{3,})", text)
    if match:
        return "@" + match.group(1)

    # -1001234567890 / 1234567890
    if re.fullmatch(r"-?\d{5,}", text):
        return text

    # Anything else is meant to be a @username. Validate it, because a typo
    # such as "@", "-" or "https://t.me/" used to become "@@"/"@-"/"@https://t.me/"
    # and then fail deep inside getChat with a baffling error.
    candidate = "@" + text.lstrip("@")
    if not re.fullmatch(r"@[A-Za-z][A-Za-z0-9_]{2,}", candidate):
        return ""
    return candidate


def is_numeric_id(value: str | int | None) -> bool:
    return bool(re.fullmatch(r"-?\d{5,}", str(value or "").strip()))


async def resolve_channel_http(bot_token: str, target: str | int) -> int:
    """
    Resolve a channel target to its numeric id using getChat (no aiogram dependency).
    Raises RuntimeError with a human-readable reason on failure.
    """
    want = normalize_target(target)
    if not want:
        raise RuntimeError("No channel target given (TARGET_CHANNEL_ID is empty).")
    if is_numeric_id(want):
        return int(want)

    url = f"{API_ROOT}/bot{bot_token}/getChat"
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.post(url, json={"chat_id": want})
    data = resp.json()

    if not data.get("ok"):
        desc = data.get("description", "unknown error")
        raise RuntimeError(
            f"Bot API could not resolve {want!r}: {desc}. "
            "Check the channel username is spelled exactly right, that the channel is "
            "public, and that your bot was added to it (admin is required for invites)."
        )
    return int(data["result"]["id"])


async def resolve_channel_aiogram(bot, target: str | int) -> int:
    """Resolve using an aiogram Bot instance (reuses its session/connection pool)."""
    want = normalize_target(target)
    if not want:
        raise RuntimeError("No channel target configured.")
    if is_numeric_id(want):
        return int(want)

    chat = await bot.get_chat(want)
    return int(chat.id)


class ChannelIdCache:
    """Tiny cache so we call getChat at most once per process."""

    def __init__(self) -> None:
        self._id: int = 0

    @property
    def value(self) -> int:
        return self._id

    def set(self, channel_id: int) -> None:
        self._id = channel_id

    async def get(self, bot, target: str | int) -> int:
        if self._id:
            return self._id
        self._id = await resolve_channel_aiogram(bot, target)
        return self._id


channel_cache = ChannelIdCache()
