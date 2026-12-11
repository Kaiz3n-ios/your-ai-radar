import sqlite3
from pathlib import Path
from typing import Optional


class Database:
    """Lightweight SQLite state manager for referrals, deduplicated repos, and drafts."""

    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY,
                    username TEXT,
                    first_name TEXT,
                    invite_link TEXT UNIQUE,
                    invites_count INTEGER DEFAULT 0,
                    vault_unlocked INTEGER DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS referral_joins (
                    invited_user_id INTEGER PRIMARY KEY,
                    referrer_user_id INTEGER NOT NULL,
                    joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(referrer_user_id) REFERENCES users(user_id)
                );

                CREATE TABLE IF NOT EXISTS seen_items (
                    item_key TEXT PRIMARY KEY,
                    source TEXT NOT NULL,
                    title TEXT,
                    url TEXT,
                    discovered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS drafts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    item_key TEXT UNIQUE,
                    html_text TEXT NOT NULL,
                    repo_url TEXT NOT NULL,
                    status TEXT DEFAULT 'pending',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                """
            )

    # --- Referral Methods ---
    def upsert_user(
        self, user_id: int, username: Optional[str], first_name: Optional[str]
    ) -> dict:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO users (user_id, username, first_name)
                VALUES (?, ?, ?)
                ON CONFLICT(user_id) DO UPDATE SET
                    username = excluded.username,
                    first_name = excluded.first_name
                """,
                (user_id, username or "", first_name or "Builder"),
            )
            row = conn.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)).fetchone()
            return dict(row)

    def save_invite_link(self, user_id: int, invite_link: str) -> None:
        with self._connect() as conn:
            conn.execute(
                "UPDATE users SET invite_link = ? WHERE user_id = ?",
                (invite_link, user_id),
            )

    def get_user_by_invite_link(self, invite_link: str) -> Optional[dict]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM users WHERE invite_link = ?", (invite_link,)
            ).fetchone()
            return dict(row) if row else None

    def get_user(self, user_id: int) -> Optional[dict]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)).fetchone()
            return dict(row) if row else None

    def record_referral(self, invited_user_id: int, referrer_user_id: int) -> Optional[int]:
        """
        Records a unique join. Prevents self-referrals and duplicate leave/rejoin gaming.
        Returns new invite count if counted, or None if ignored.
        """
        if invited_user_id == referrer_user_id:
            return None

        with self._connect() as conn:
            # The referrer must exist BEFORE we burn the invited user's single
            # slot: referral_joins.invited_user_id is UNIQUE, so inserting a row
            # for an unknown referrer made that user uncountable for everyone
            # else, forever (SQLite does not enforce the foreign key by default).
            referrer = conn.execute(
                "SELECT 1 FROM users WHERE user_id = ?", (referrer_user_id,)
            ).fetchone()
            if not referrer:
                return None

            existing = conn.execute(
                "SELECT 1 FROM referral_joins WHERE invited_user_id = ?",
                (invited_user_id,),
            ).fetchone()
            if existing:
                return None

            conn.execute(
                "INSERT INTO referral_joins (invited_user_id, referrer_user_id) VALUES (?, ?)",
                (invited_user_id, referrer_user_id),
            )
            conn.execute(
                "UPDATE users SET invites_count = invites_count + 1 WHERE user_id = ?",
                (referrer_user_id,),
            )
            row = conn.execute(
                "SELECT invites_count FROM users WHERE user_id = ?", (referrer_user_id,)
            ).fetchone()
            return row["invites_count"] if row else None

    def mark_vault_unlocked(self, user_id: int) -> None:
        with self._connect() as conn:
            conn.execute("UPDATE users SET vault_unlocked = 1 WHERE user_id = ?", (user_id,))

    def get_leaderboard(self, limit: int = 10) -> list[dict]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT first_name, username, invites_count
                FROM users
                WHERE invites_count > 0
                ORDER BY invites_count DESC, created_at ASC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
            return [dict(r) for r in rows]

    # --- Content Deduplication & Drafts ---
    def is_seen(self, item_key: str) -> bool:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT 1 FROM seen_items WHERE item_key = ?", (item_key,)
            ).fetchone()
            return row is not None

    def mark_seen(self, item_key: str, source: str, title: str, url: str) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR IGNORE INTO seen_items (item_key, source, title, url)
                VALUES (?, ?, ?, ?)
                """,
                (item_key, source, title, url),
            )

    def create_draft(self, item_key: str, html_text: str, repo_url: str) -> int:
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT OR REPLACE INTO drafts (item_key, html_text, repo_url, status)
                VALUES (?, ?, ?, 'pending')
                """,
                (item_key, html_text, repo_url),
            )
            return int(cur.lastrowid)

    def get_draft(self, draft_id: int) -> Optional[dict]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM drafts WHERE id = ?", (draft_id,)).fetchone()
            return dict(row) if row else None

    def update_draft_status(self, draft_id: int, status: str) -> None:
        with self._connect() as conn:
            conn.execute("UPDATE drafts SET status = ? WHERE id = ?", (status, draft_id))
