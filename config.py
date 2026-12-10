import os
from dataclasses import dataclass, field
from pathlib import Path
from dotenv import load_dotenv

from modules.channel_resolver import is_numeric_id

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def _parse_list(val: str) -> list[str]:
    if not val:
        return []
    return [item.strip().lstrip("@") for item in val.split(",") if item.strip()]


@dataclass
class Settings:
    bot_token: str = os.getenv("BOT_TOKEN", "")
    admin_user_id: int = int(os.getenv("ADMIN_USER_ID", "0") or "0")
    # Accepts a numeric id (-100...) OR a public @username OR a t.me link.
    # The real numeric id is resolved at startup by modules/channel_resolver.py,
    # so you never have to hunt for -100... manually.
    target_channel_raw: str = (
        os.getenv("TARGET_CHANNEL_ID", "").strip()
        or os.getenv("TARGET_CHANNEL_USERNAME", "").strip()
    )
    target_channel_username: str = os.getenv("TARGET_CHANNEL_USERNAME", "").strip()
    # Filled in automatically after resolution (0 until then).
    target_channel_id: int = field(
        default_factory=lambda: int(os.getenv("TARGET_CHANNEL_ID", "0") or "0")
        if is_numeric_id(os.getenv("TARGET_CHANNEL_ID", "0"))
        else 0
    )

    approval_mode: bool = os.getenv("APPROVAL_MODE", "true").lower() in ("true", "1", "yes")
    scan_interval_hours: int = int(os.getenv("SCAN_INTERVAL_HOURS", "4") or "4")

    required_invites: int = int(os.getenv("REQUIRED_INVITES_FOR_VAULT", "3") or "3")
    vault_reward_url: str = os.getenv("VAULT_REWARD_URL", "https://example.com/vault")
    vault_reward_title: str = os.getenv(
        "VAULT_REWARD_TITLE", "The Ultimate Free AI Repos & Prompts Vault"
    )

    affiliate_button_text: str = os.getenv("AFFILIATE_BUTTON_TEXT", "").strip()
    affiliate_url: str = os.getenv("AFFILIATE_URL", "").strip()

    @property
    def affiliate_enabled(self) -> bool:
        """False when the affiliate URL is empty or still a template placeholder.

        This is what stops a dead `example.com/?ref=your_id` button from ever
        being attached to a real channel post.
        """
        url = self.affiliate_url.strip().lower()
        if not url or not self.affiliate_button_text.strip():
            return False
        if any(bad in url for bad in ("example.com", "your_id", "your-id", "yoursite", "affiliate_link")):
            return False
        return url.startswith(("http://", "https://", "tg://"))

    tg_api_id: int = int(os.getenv("TG_API_ID", "0") or "0")
    tg_api_hash: str = os.getenv("TG_API_HASH", "").strip()
    watch_groups: list[str] = field(
        default_factory=lambda: _parse_list(os.getenv("WATCH_GROUPS", ""))
    )
    watch_keywords: list[str] = field(
        default_factory=lambda: [
            k.strip().lower()
            for k in os.getenv(
                "WATCH_KEYWORDS",
                "free repo,open source alternative,best ai tool,local llm,github repo",
            ).split(",")
            if k.strip()
        ]
    )

    db_path: Path = BASE_DIR / "data" / "growth_suite.db"

    @property
    def channel_target(self) -> str:
        """What we hand to the Bot API: a numeric id string or '@publicusername'."""
        return self.target_channel_raw or self.target_channel_username

    @property
    def channel_link(self) -> str:
        uname = self.target_channel_username.lstrip("@")
        if uname:
            return f"https://t.me/{uname}"
        raw = self.target_channel_raw
        return f"https://t.me/{raw.lstrip('@')}" if raw and not raw.startswith("-100") else "https://t.me"


settings = Settings()
