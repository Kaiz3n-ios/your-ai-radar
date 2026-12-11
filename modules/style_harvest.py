"""Harvest post *structure* from public Telegram channels (t.me/s/ preview pages).

Why: the Bot API exposes no analytics, so we cannot see what works on our own
channel. Public preview pages are readable without any key and DO show view
counts, which gives us same-medium performance data.

What we take: structure only — first-line length, body length, emoji count,
whether there is a link, a number, a question, a CTA. We never republish text.

Two guards learned from real data (2026-12-10):
  * posts younger than 48h read ~30-800 views while steady state is ~3,000,
    so young posts are excluded or they poison the "top" list
  * invite-link channels (t.me/+hash) have no /s/ preview at all
"""
from __future__ import annotations

import datetime as dt
import html
import json
import os
import re
import statistics
from dataclasses import asdict, dataclass, field
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
STYLE_FILE = BASE / "data" / "style.json"

MIN_AGE_HOURS = 48          # younger than this and the view count is meaningless
MAX_AGE_DAYS = 45           # older than this and the format may be stale
TOP_FRACTION = 0.25          # keep the top quartile as "what works"
MAX_EXEMPLARS = 3
EXEMPLAR_MAX_CHARS = 90

EMOJI_RE = re.compile(
    "[" "\U0001F300-\U0001FAFF" "\U00002600-\U000027BF" "\U0001F1E6-\U0001F1FF" "\U00002B00-\U00002BFF" "]"
)
URL_RE = re.compile(r"https?://\S+|t\.me/\S+|@[A-Za-z0-9_]{3,}")
CTA_WORDS = ("join", "try", "get", "grab", "check", "start", "unlock", "free", "click", "install")


@dataclass
class Post:
    channel: str
    when: str
    views: int
    text: str

    @property
    def first_line(self) -> str:
        return (self.text.split("\n")[0] if self.text else "").strip()


@dataclass
class ChannelStats:
    channel: str
    subscribers: int = 0
    posts: list[Post] = field(default_factory=list)
    note: str = ""

    @property
    def usable(self) -> list[Post]:
        return [p for p in self.posts if p.views > 0]


def _views_to_int(raw: str) -> int:
    raw = (raw or "").strip().replace("\u00a0", "").replace(" ", "")
    m = re.match(r"^([\d.]+)\s*([KMkm]?)$", raw)
    if not m:
        return 0
    num = float(m.group(1))
    mult = {"k": 1e3, "m": 1e6}.get(m.group(2).lower(), 1)
    return int(num * mult)


def parse_preview_html(page: str, channel: str, now: dt.datetime | None = None,
                       min_age_hours: int = MIN_AGE_HOURS,
                       max_age_days: int = MAX_AGE_DAYS) -> ChannelStats:
    """Parse a t.me/s/<channel> page. Pure function — no network, testable."""
    now = now or dt.datetime.now(dt.timezone.utc)
    stats = ChannelStats(channel=channel)

    sub = re.search(r'counter_value">([\d.,]+[KM]?)</span>\s*<span class="counter_type">subscribers', page)
    if sub:
        stats.subscribers = _views_to_int(sub.group(1))

    blocks = re.split(r"tgme_widget_message_wrap", page)[1:]
    skipped_young = skipped_old = 0
    for block in blocks:
        views_m = re.search(r'tgme_widget_message_views">([^<]+)', block)
        when_m = re.search(r'datetime="([^"]+)"', block)
        text_m = re.findall(r'class="tgme_widget_message_text[^"]*"[^>]*>(.*?)</div>', block, re.S)
        if not text_m:
            continue  # media-only or service message

        raw = text_m[0].replace("<br/>", "\n").replace("<br />", "\n").replace("<br>", "\n")
        text = html.unescape(re.sub(r"<[^>]+>", "", raw)).strip()
        if not text:
            continue

        when = when_m.group(1) if when_m else ""
        age_h = None
        if when:
            try:
                ts = dt.datetime.fromisoformat(when.replace("Z", "+00:00"))
                if ts.tzinfo is None:
                    ts = ts.replace(tzinfo=dt.timezone.utc)
                age_h = (now - ts).total_seconds() / 3600
            except Exception:
                age_h = None

        # a post that is 3 hours old has 34 views because nobody has read it yet
        if age_h is not None and age_h < min_age_hours:
            skipped_young += 1
            continue
        # and a January post tells us about January's formats, not December's
        if age_h is not None and age_h > max_age_days * 24:
            skipped_old += 1
            continue

        stats.posts.append(Post(channel=channel, when=when,
                                views=_views_to_int(views_m.group(1)) if views_m else 0,
                                text=text))

    notes = []
    if skipped_young:
        notes.append(f"{skipped_young} younger than {min_age_hours}h")
    if skipped_old:
        notes.append(f"{skipped_old} older than {max_age_days}d")
    if notes:
        stats.note = "excluded: " + ", ".join(notes)
    return stats


def features(post: Post) -> dict:
    """Structural fingerprint of a post — the only thing we ever reuse."""
    first = post.first_line
    text = post.text
    low = text.lower()
    return {
        "first_line_len": len(first),
        "body_len": len(text),
        "lines": text.count("\n") + 1,
        "emoji": len(EMOJI_RE.findall(text)),
        "starts_emoji": bool(EMOJI_RE.match(first)),
        "has_link": bool(re.search(r"https?://", text)),
        "has_number": bool(re.search(r"\d", first)),
        "has_question": "?" in first,
        "has_cta": any(w in low for w in CTA_WORDS),
        "views": post.views,
        }


def analyse(stats: list[ChannelStats]) -> dict:
    """Per-channel stats plus a normalised top quartile across channels."""
    channels, pool = [], []
    for ch in stats:
        usable = ch.usable
        if not usable:
            channels.append({"channel": ch.channel, "subscribers": ch.subscribers,
                             "posts": 0, "note": ch.note or "no readable posts"})
            continue
        views = [p.views for p in usable]
        median = int(statistics.median(views))
        # normalise across channels of very different size
        for p in usable:
            pool.append((p, p.views / median if median else 0))
        channels.append({
            "channel": ch.channel,
            "subscribers": ch.subscribers,
            "posts": len(usable),
            "median_views": median,
            "max_views": max(views),
            "median_vs_subs": round(median / ch.subscribers, 3) if ch.subscribers else None,
            "note": ch.note,
        })

    if not pool:
        return {"channels": channels, "top": [], "summary": {}}

    pool.sort(key=lambda pair: pair[1], reverse=True)
    keep = max(1, int(len(pool) * TOP_FRACTION))
    top = [p for p, _ in pool[:keep]]

    top_feats = [features(p) for p in top]
    avg = lambda k: round(sum(f[k] for f in top_feats) / len(top_feats), 1)  # noqa: E731

    return {
        "channels": channels,
        "top": [
            {"channel": p.channel, "views": p.views, "first_line": p.first_line[:140], **features(p)}
            for p in top
        ],
        "summary": {
            "sampled_posts": len(pool),
            "top_count": len(top),
            "avg_first_line_len": avg("first_line_len"),
            "avg_body_len": avg("body_len"),
            "pct_with_emoji_start": round(100 * sum(f["starts_emoji"] for f in top_feats) / len(top_feats)),
            "pct_with_number": round(100 * sum(f["has_number"] for f in top_feats) / len(top_feats)),
            "pct_with_link": round(100 * sum(f["has_link"] for f in top_feats) / len(top_feats)),
        },
    }


def style_brief(data: dict) -> str:
    """A prompt fragment describing what works. Structure only — no borrowed copy."""
    s = data.get("summary") or {}
    if not s or not data.get("top"):
        return ""
    exemplars = []
    for t in data["top"][:MAX_EXEMPLARS]:
        line = URL_RE.sub("", t["first_line"]).strip()
        line = re.sub(r"\s{2,}", " ", line)[:EXEMPLAR_MAX_CHARS]
        if line:
            exemplars.append(line)
    if not exemplars:
        return ""
    return (
        "STYLE — posts that performed best in this niche recently looked like this "
        "(opening lines only, do not copy the wording):\n"
        + "\n".join(f'  · "{e}"' for e in exemplars)
        + f"\nAverages for the top {s['top_count']} posts: opening line {s['avg_first_line_len']} chars, "
        f"whole post {s['avg_body_len']} chars, {s['pct_with_emoji_start']}% open with an emoji, "
        f"{s['pct_with_number']}% put a number in the opening line, {s['pct_with_link']}% contain a link.\n"
        "Match that shape. Keep the meaning accurate."
    )


async def harvest(channels: list[str], timeout: float = 20.0,
                  min_age_hours: int = MIN_AGE_HOURS,
                  max_age_days: int = MAX_AGE_DAYS) -> dict:
    """Fetch and analyse public preview pages. Never raises."""
    import httpx

    stats, skipped = [], []
    async with httpx.AsyncClient(timeout=timeout, follow_redirects=False,
                                 headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64)"}) as client:
        for ch in channels:
            handle = ch.strip().lstrip("@").replace("https://t.me/", "").replace("t.me/", "")
            if not re.fullmatch(r"[A-Za-z0-9_]{4,64}", handle):
                skipped.append({"channel": handle, "reason": "not a public username (invite link?)"})
                continue
            try:
                r = await client.get(f"https://t.me/s/{handle}")
            except Exception as exc:
                skipped.append({"channel": handle, "reason": f"{exc.__class__.__name__}"})
                continue
            if r.status_code != 200:
                skipped.append({"channel": handle, "reason": f"HTTP {r.status_code} — no public preview"})
                continue
            stats.append(parse_preview_html(r.text, handle, min_age_hours=min_age_hours,
                                            max_age_days=max_age_days))

    data = analyse(stats)
    data["skipped"] = skipped
    data["harvested_at"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    data["brief"] = style_brief(data)
    return data


def save(data: dict) -> None:
    STYLE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STYLE_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")


def load() -> dict:
    try:
        return json.loads(STYLE_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def is_fresh(max_age_hours: int = 24) -> bool:
    data = load()
    try:
        ts = dt.datetime.fromisoformat(data["harvested_at"])
        return (dt.datetime.now(dt.timezone.utc) - ts).total_seconds() < max_age_hours * 3600
    except Exception:
        return False


if __name__ == "__main__":
    import asyncio
    import sys

    chans = sys.argv[1:] or [c for c in os.getenv("STYLE_CHANNELS", "").split(",") if c.strip()]
    if not chans:
        print("usage: python3 -m modules.style_harvest @chan1 @chan2   (or set STYLE_CHANNELS)")
        raise SystemExit(2)
    result = asyncio.run(harvest(chans))
    print(json.dumps(result, indent=2)[:4000])
