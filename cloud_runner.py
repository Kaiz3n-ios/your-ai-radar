"""
Serverless Cloud Runner for GitHub Actions — free 24/7 automation.
-------------------------------------------------------------------
What changed in this build (Phase 2):
  * SOURCE ROTATION      — Trending/Search/HackerNews take turns instead of Trending always winning
  * QUALITY GATE         — skips weak repos (min stars, thin description, no README)
  * LLM SUMMARIES        — optional: GROQ_API_KEY or GEMINI_API_KEY rewrites the description
                           into 1-2 punchy lines + a "who it's for" tag. No key = clean fallback.
  * SHARE BUTTON         — adds a 1-tap "Share" button (more forwards than text CTAs)
  * SUNDAY DIGEST        — `--digest` posts a weekly roundup from stored history
  * --dry-run            — shows what it WOULD post, touches nothing

Files it maintains (committed back by the workflow):
  data/seen_cloud.json     dedupe keys (kept small)
  data/history_cloud.json  last 100 posts with metadata, for the digest
"""

from __future__ import annotations

import argparse
import asyncio
import datetime as dt
import html
import json
import os
import re
from pathlib import Path
from urllib.parse import quote

import httpx

from modules.channel_resolver import resolve_channel_http
from modules.llm_reply import JARGON, looks_jargony, parse_llm_reply
from modules.content_engine import (
    DiscoveredItem,
    _stars_to_int,
    canonical_repo_key,
    fetch_fresh_github_ai_repos,
    fetch_github_trending,
    fetch_hackernews_ai_gems,
    format_telegram_post,
)

BASE = Path(__file__).resolve().parent
VERSION = (BASE / "VERSION").read_text(encoding="utf-8").strip() if (BASE / "VERSION").exists() else "dev"
STYLE_CHANNELS = [c.strip() for c in os.getenv("STYLE_CHANNELS", "").split(",") if c.strip()]
STYLE_MAX_AGE_HOURS = int(os.getenv("STYLE_MAX_AGE_HOURS", "24"))
STYLE_BRIEF = ""          # set at runtime from the harvested style data

SEEN_FILE = BASE / "data" / "seen_cloud.json"
HISTORY_FILE = BASE / "data" / "history_cloud.json"

# ---- tunables (env overridable, all default to sane values) -----------------
MIN_STARS = int(os.getenv("MIN_STARS", "300") or "300")
# How old a repo may be and still be announced as new. Trending is exempt (the
# header claims "trending", which is true regardless of when it was created);
# Search and HN are not, because those posts imply novelty.
MAX_REPO_AGE_DAYS = int(os.getenv("MAX_REPO_AGE_DAYS", "120"))
# Two triggers exist (GitHub's cron backup + the Cloudflare dispatcher). If both
# fire, this prevents two different repos going out minutes apart.
MIN_MINUTES_BETWEEN_POSTS = int(os.getenv("MIN_MINUTES_BETWEEN_POSTS", "90"))
MIN_STARS_HN = int(os.getenv("MIN_STARS_HN", "40") or "40")
MIN_DESC_CHARS = int(os.getenv("MIN_DESC_CHARS", "25") or "25")
DIGEST_TOP_N = int(os.getenv("DIGEST_TOP_N", "5") or "5")
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "").strip().lower()   # groq | gemini | "" (off)


# ============================================================ storage helpers
def load_seen() -> set[str]:
    if not SEEN_FILE.exists():
        return set()
    try:
        data = json.loads(SEEN_FILE.read_text(encoding="utf-8"))
    except Exception:
        return set()
    # a dict/list-of-non-strings means the file is corrupted, not that those are keys
    if not isinstance(data, list):
        return set()
    return {k for k in data if isinstance(k, str)}


def save_seen(seen: set[str]) -> None:
    SEEN_FILE.parent.mkdir(parents=True, exist_ok=True)
    SEEN_FILE.write_text(json.dumps(sorted(seen)[-2000:], indent=2), encoding="utf-8")


def recent_history_keys(history: list[dict], days: int = 14) -> set[str]:
    """Keys posted recently, recovered from history.

    Belt and braces: if the state commit ever fails (rejected push, read-only
    token), seen_cloud.json goes stale and the next run reposts the same repo.
    history carries the same keys with timestamps, so dedupe from both.
    """
    cutoff = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)
    keys: set[str] = set()
    for entry in history:
        if not isinstance(entry, dict):   # corrupt state must never kill a run
            continue
        key = entry.get("key")
        if not key or not isinstance(key, str):
            continue
        try:
            ts = dt.datetime.fromisoformat(str(entry.get("ts", "")))
            if ts.tzinfo is None:
                ts = ts.replace(tzinfo=dt.timezone.utc)
        except Exception:
            keys.add(key)  # unparseable timestamp: assume recent
            continue
        if ts >= cutoff:
            keys.add(key)
            canon = canonical_repo_key(str(entry.get("url", "")))
            if canon:
                keys.add(canon)
    return keys


def load_history() -> list[dict]:
    if not HISTORY_FILE.exists():
        return []
    try:
        data = json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
        # Anything that is not a dict would blow up when the digest reads
        # h["slug"], so drop junk instead of trusting the file.
        return [e for e in data if isinstance(e, dict)] if isinstance(data, list) else []
    except Exception:
        return []


def save_history(history: list[dict]) -> None:
    HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
    HISTORY_FILE.write_text(json.dumps(history[-100:], indent=2), encoding="utf-8")


# =============================================================== quality gate
async def has_readme(slug: str, client: httpx.AsyncClient) -> bool:
    """
    One cheap API call: does the repo actually ship a README?

    Only a 404 means "no README". A 403 is GitHub's unauthenticated rate limit
    (60/hour) and MUST NOT be read as "no README" — that bug skipped every good
    repo on the first dry run. Set GITHUB_TOKEN to raise the limit to 5,000/hour.
    """
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "AIRadarBot/1.0"}
    token = os.getenv("GITHUB_TOKEN", "").strip()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    try:
        r = await client.get(f"https://api.github.com/repos/{slug}/readme", headers=headers)
        if r.status_code == 404:
            return False
        if r.status_code != 200:
            print(f"[readme] {slug}: HTTP {r.status_code} (rate limit?) — not skipping")
        return True
    except Exception:
        return True  # network hiccup must never block a good post


def passes_quality(item: DiscoveredItem) -> tuple[bool, str]:
    """Returns (ok, reason). Cheap checks first."""
    if len(item.description.strip()) < MIN_DESC_CHARS:
        return False, f"description too thin ({len(item.description.strip())} chars)"
    if item.source.startswith("github"):
        if item.stars_int and item.stars_int < MIN_STARS:
            return False, f"only {item.stars_int} stars (< {MIN_STARS})"
    elif item.source == "hackernews":
        if item.stars_int and item.stars_int < MIN_STARS_HN:
            return False, f"only {item.stars_int} HN points (< {MIN_STARS_HN})"
    if re.search(r"^(test|todo|wip|my first|experiment)\b", item.title.strip().lower()):
        return False, "placeholder-looking title"

    # freshness: a repo created in March cannot be announced as new in December
    if item.created_at and item.source != "github_trending":
        try:
            created = dt.date.fromisoformat(item.created_at[:10])
            age = (dt.date.today() - created).days
            if age > MAX_REPO_AGE_DAYS:
                return False, f"created {item.created_at[:10]} ({age}d old > {MAX_REPO_AGE_DAYS})"
        except Exception:
            pass
    return True, ""


# ============================================================ LLM summaries
SUMMARY_PROMPT = (
    "You write terse Telegram posts for a free-AI-tools channel.\n"
    "Given a GitHub repo name and its description, reply with STRICT JSON only:\n"
    '{"summary": "<=140 chars", "who_for": "<=60 chars"}\n'
    "\n"
    "SUMMARY RULE — explain it in one or two sentences a smart 12-year-old could understand.\n"
    "Lead with what the user can DO with it, not how it is built.\n"
    "Banned unless the description makes them unavoidable: LLM, inference, transformer, gradient,\n"
    "embedding, quantized, fine-tune, RAG, vector, agentic, orchestration, framework, pipeline.\n"
    "No hype (revolutionary, game-changing, blazing), no emoji, no markdown, no code.\n"
    "Good: \"An AI that edits its own code to get better. Built in Lisp.\"\n"
    "Bad:  \"An agentic self-modifying inference pipeline for symbolic Lisp workloads.\"\n"
    "\n"
    "WHO_FOR RULE — one short human phrase, starting with a role or situation,\n"
    "e.g. \'devs whose laptop can\'t run big models\', \'students learning Rust\'.\n"
    "\n"
    "Never invent features that are not implied by the description."
)


# Gemini model strings rot fast: gemini-2.0-flash was SHUT DOWN 2026-06-01 and
# gemini-2.5-flash is routed away as of 2026-12-01. Never hardcode one name —
# try newest -> older aliases, use the first that answers.
GEMINI_CHAIN = [
    "gemini-3.5-flash-lite",   # current cheap/fast tier (2.5-flash's successor)
    "gemini-3.8-flash",        # current general tier
    "gemini-flash-latest",     # rolling alias, survives renames
    "gemini-2.5-flash-lite",   # last resort if the key has legacy access
]


def gemini_models() -> list[str]:
    """LLM_MODEL override first, then the fallback chain (deduped, order kept)."""
    override = os.getenv("LLM_MODEL", "").strip()
    chain = [override] if override else []
    chain += [m for m in GEMINI_CHAIN if m not in chain]
    return chain


def gemini_hint(status: int, body: str) -> str:
    """Map a Gemini failure to a concrete fix, so logs are actionable."""
    if status == 400 and "API_KEY_INVALID" in body:
        return "key rejected — wrong key, or it was revoked at aistudio.google.com/apikey"
    if status == 403:
        return "key lacks permission — check the Generative Language API is enabled for its project"
    if status == 404:
        return "model retired/unknown — trying the next model in the chain"
    if status == 429:
        return "free-tier quota hit (requests/day) — summaries pause, posts continue"
    if status >= 500:
        return "Google-side error — temporary, posts continue without summaries"
    return "unexpected response"


def build_system_prompt() -> str:
    """Base prompt plus the harvested style brief, when we have one."""
    if not STYLE_BRIEF:
        return SUMMARY_PROMPT
    return f"{SUMMARY_PROMPT}\n\n{STYLE_BRIEF}"


async def summarize(item: DiscoveredItem) -> tuple[str, str]:
    """Free-tier LLM summary. Returns ("","") when unavailable — never raises."""
    if LLM_PROVIDER not in ("groq", "gemini"):
        return "", ""

    system_prompt = build_system_prompt()
    user_msg = f"Repo: {item.title}\nDescription: {item.description}"
    text = ""

    try:
        async with httpx.AsyncClient(timeout=25.0) as client:
            if LLM_PROVIDER == "groq":
                key = os.getenv("GROQ_API_KEY", "").strip()
                if not key:
                    print("[llm] GROQ_API_KEY missing — skipping summaries")
                    return "", ""
                r = await client.post(
                    "https://api.groq.com/openai/v1/chat/completions",
                    headers={"Authorization": f"Bearer {key}"},
                    json={
                        "model": os.getenv("LLM_MODEL", "llama-3.1-8b-instant"),
                        "temperature": 0.3,
                        "max_tokens": 200,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_msg},
                        ],
                    },
                )
                r.raise_for_status()
                text = r.json()["choices"][0]["message"]["content"]
            else:  # gemini
                key = os.getenv("GEMINI_API_KEY", "").strip()
                if not key:
                    print("[llm] GEMINI_API_KEY missing — skipping summaries")
                    return "", ""
                # key travels in a header, never the URL: httpx error messages
                # quote the full URL, which would leak the key into Actions logs.
                last_err = ""
                for model in gemini_models():
                    try:
                        r = await client.post(
                            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                            headers={"x-goog-api-key": key},
                            json={
                                "systemInstruction": {"parts": [{"text": system_prompt}]},
                                "contents": [{"parts": [{"text": user_msg}]}],
                                "generationConfig": {
                                    "temperature": 0.3,
                                    "maxOutputTokens": 512,  # room for thinking models
                                },
                            },
                        )
                    except httpx.HTTPError as net_exc:
                        last_err = f"{net_exc.__class__.__name__}"
                        print(f"[llm] {model}: network error ({last_err})")
                        continue

                    if r.status_code != 200:
                        body = r.text[:400]
                        last_err = f"HTTP {r.status_code}"
                        print(f"[llm] {model}: HTTP {r.status_code} — {gemini_hint(r.status_code, body)}")
                        continue

                    data = r.json()
                    cands = data.get("candidates") or []
                    if not cands:
                        block = (data.get("promptFeedback") or {}).get("blockReason", "no candidates")
                        last_err = str(block)
                        print(f"[llm] {model}: empty response ({block})")
                        continue
                    parts = (cands[0].get("content") or {}).get("parts") or []
                    # join every text part; skip thought parts that carry no text
                    text = "".join(pt.get("text", "") for pt in parts).strip()
                    if not text:
                        finish = cands[0].get("finishReason", "?")
                        last_err = f"no text (finishReason={finish})"
                        print(f"[llm] {model}: no text (finishReason={finish})")
                        continue
                    print(f"[llm] {model}: ok")
                    break
                else:
                    print(f"[llm] all models failed ({last_err}) — using repo description")
                    return "", ""
    except Exception as exc:
        print(f"[llm] summary failed ({exc.__class__.__name__}: {exc}) — using repo description")
        return "", ""

    return _summarise_reply(text)


def _summarise_reply(text: str) -> tuple[str, str]:
    """Keep the jargon warning here, delegating the parsing to modules.llm_reply."""
    summary, who_for = parse_llm_reply(text)
    if summary and looks_jargony(summary):
        print(f"[llm] summary still jargon-y, keeping it but flagging: {summary[:60]}…")
    return summary, who_for


# ========================================================== source rotation
FETCHERS = {
    "trending": fetch_github_trending,
    "search": fetch_fresh_github_ai_repos,
    "hn": fetch_hackernews_ai_gems,
}
# 50% trending, 25% search, 25% hacker news — Trending still leads, nothing starves.
ROTATION = ["trending", "search", "trending", "hn"]


def todays_rotation_slot() -> int:
    """Deterministic slot so the same hour always picks the same source."""
    now = dt.datetime.now(dt.timezone.utc)
    slot = {4: 0, 10: 1, 16: 2}.get(now.hour, now.hour % 3)
    return (now.timetuple().tm_yday * 3 + slot) % len(ROTATION)


async def discover(forced_source: str | None = None) -> tuple[list[DiscoveredItem], str]:
    """Fetch with rotation: the day's primary source first, others as fallback."""
    primary = forced_source or ROTATION[todays_rotation_slot()]
    order = [primary] + [k for k in ("trending", "search", "hn") if k != primary]

    items: list[DiscoveredItem] = []
    primary_found = 0
    for name in order:
        try:
            found = await FETCHERS[name]()
            items.extend(found)
            if name == primary:
                primary_found = len(found)
            print(f"[source] {name}: +{len(found)} (total {len(items)})")
        except Exception as exc:
            print(f"[warn] {name} failed: {exc}")
    if primary_found == 0 and items:
        print(f"[source] primary={primary} produced no items — falling back to others")
    return items, primary


# ================================================================== Telegram
def _public_channel_handle(channel_username: str) -> str:
    raw = str(channel_username or "").strip().lstrip("@")
    if not raw or raw.lower() in {"yourchannel", "youraichannel", "dryrun"}:
        return ""
    if re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{3,}", raw):
        return raw
    return ""


def build_keyboard(
    item: DiscoveredItem,
    bot_username: str,
    affine: tuple[str, str],
    share_target: str = "",
) -> list:
    aff_text, aff_url = affine
    # Share the Telegram channel/post URL (not raw GitHub) so forwards actually
    # bring new subscribers to the channel.
    target = share_target or item.url
    share_label = f"Free AI repo worth a look: {item.title}"
    if share_target and "t.me/" in share_target:
        share_label = f"Daily free AI repo: {item.title} — join for more"
    # Percent-encode both params. Unencoded, a title containing "&" or "#"
    # truncated the share text, and a URL with "?" leaked its own query.
    share = (
        "https://t.me/share/url?url=" + quote(target, safe="")
        + "&text=" + quote(share_label, safe="")
    )
    buttons = [
        [{"text": "📂 Open Repo / Tool", "url": item.url}],
        [{"text": "📤 Share to Channel / Friends", "url": share}],
    ]
    if bot_username:
        buttons.append(
            [{"text": "🎁 Unlock the Free AI Vault", "url": f"https://t.me/{bot_username.lstrip('@')}?start=vault"}]
        )
    if aff_text and aff_url:
        buttons.append([{"text": aff_text, "url": aff_url}])
    return buttons


async def send(bot_token: str, chat_id, html_text: str, buttons: list, dry: bool) -> dict:
    if dry:
        print("[dry-run] would send:\n" + html_text + "\n")
        return {"ok": True, "dry": True}
    async with httpx.AsyncClient(timeout=25.0) as client:
        r = await client.post(
            f"https://api.telegram.org/bot{bot_token}/sendMessage",
            json={
                "chat_id": chat_id,
                "text": html_text,
                "parse_mode": "HTML",
                "reply_markup": {"inline_keyboard": buttons},
                "disable_web_page_preview": False,
            },
        )
        data = r.json()
        if not data.get("ok"):
            raise RuntimeError(f"sendMessage failed: {data.get('description')} ({data.get('error_code')})")
        return data


async def update_reply_markup(bot_token: str, chat_id, message_id: int, buttons: list) -> None:
    """Best-effort update of inline keyboard (e.g. pointing Share at the exact post URL)."""
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            r = await client.post(
                f"https://api.telegram.org/bot{bot_token}/editMessageReplyMarkup",
                json={
                    "chat_id": chat_id,
                    "message_id": message_id,
                    "reply_markup": {"inline_keyboard": buttons},
                },
            )
            data = r.json()
            if not data.get("ok"):
                print(f"[warn] editMessageReplyMarkup skipped: {data.get('description')}")
    except Exception as exc:
        print(f"[warn] editMessageReplyMarkup skipped ({exc.__class__.__name__})")


# ==================================================================== digest
def build_digest(history: list[dict], channel: str, bot_username: str = "") -> str:
    week_ago = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=7)
    recent = []
    for h in history:
        if not isinstance(h, dict):
            continue
        try:
            ts = dt.datetime.fromisoformat(str(h.get("ts", "")))
            if ts.tzinfo is None:
                ts = ts.replace(tzinfo=dt.timezone.utc)
        except Exception:
            continue
        if ts >= week_ago:
            recent.append(h)
    if len(recent) < 2:
        return ""   # a one-item "roundup" is not worth a post

    recent.sort(
        key=lambda h: int(h.get("stars_int") or 0) or _stars_to_int(str(h.get("stars", ""))),
        reverse=True,
    )
    top = recent[:DIGEST_TOP_N]
    safe_channel = html.escape(channel)
    lines = [
        "🗞 <b>THIS WEEK IN FREE AI</b>",
        "",
        f"<i>The {len(top)} biggest free AI tools we posted this week.</i>",
        "",
    ]
    for idx, h in enumerate(top, 1):
        title = html.escape(str(h.get("title", "?")))
        url = html.escape(str(h.get("url", "")))
        stars = html.escape(str(h.get("stars", "")))
        summary = (str(h.get("summary") or h.get("description") or "")).strip()
        if len(summary) > 110:
            summary = summary[:107].rstrip() + "…"
        safe_summary = html.escape(summary)
        lines.append(f"{idx}. <b><a href=\"{url}\">{title}</a></b> — ⭐ {stars}")
        if safe_summary:
            lines.append(f"   <i>{safe_summary}</i>")

    clean_bot = str(bot_username or "").strip().lstrip("@")
    vault_cta = (
        f"🎁 <i><a href=\"https://t.me/{html.escape(clean_bot)}?start=vault\">Unlock the Free 132-tool AI Vault</a></i>"
        if clean_bot
        else f"🎁 <i>Free 132-tool AI Vault → {safe_channel}</i>"
    )
    lines += [
        "",
        "#AI #OpenSource #WeeklyDigest #FreeTools",
        "━━━━━━━━━━━━━━━━━━",
        f"📤 <i>Forward this roundup to a dev friend → {safe_channel}</i>",
        vault_cta,
    ]
    return "\n".join(lines)


# ====================================================================== main
async def llm_selftest() -> None:
    """Prove the configured provider+key actually produce a summary. Exit 2 on failure."""
    global LLM_PROVIDER
    LLM_PROVIDER = (os.getenv("LLM_PROVIDER", "") or "").strip().lower()
    print(f"[test-llm] provider = {LLM_PROVIDER or '(unset)'}")
    if LLM_PROVIDER not in ("groq", "gemini"):
        print("[test-llm] ❌ LLM_PROVIDER must be 'gemini' or 'groq'")
        raise SystemExit(2)

    key_name = "GEMINI_API_KEY" if LLM_PROVIDER == "gemini" else "GROQ_API_KEY"
    key = os.getenv(key_name, "").strip()
    if not key:
        print(f"[test-llm] ❌ {key_name} is empty")
        raise SystemExit(2)
    masked = f"{key[:6]}…{key[-4:]}" if len(key) > 12 else "(too short — likely truncated)"
    print(f"[test-llm] {key_name} = {masked} ({len(key)} chars)")
    if len(key) < 30:
        print("[test-llm] ⚠️  Gemini keys are ~39 chars; this looks cut off")

    if LLM_PROVIDER == "gemini":
        print(f"[test-llm] model chain = {', '.join(gemini_models())}")

    sample = DiscoveredItem(
        item_key="gh:test/unsloth",
        source="github_trending",
        title="unslothai/unsloth",
        description="Fine-tune and train LLMs 2x faster with 70% less VRAM. Supports Llama, Mistral, Gemma, Qwen.",
        url="https://github.com/unslothai/unsloth",
        stars="15,485",
        language="Python",
        stars_int=15485,
    )
    summary, who_for = await summarize(sample)
    if summary:
        print("[test-llm] ✅ working")
        print(f"[test-llm]   summary : {summary}")
        print(f"[test-llm]   who_for : {who_for or '(empty)'}")
        raise SystemExit(0)
    print("[test-llm] ❌ no summary produced — see the [llm] lines above for the reason")
    raise SystemExit(2)


async def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--digest", action="store_true", help="post the weekly roundup instead")
    ap.add_argument("--dry-run", action="store_true", help="print, do not post")
    ap.add_argument("--force-source", choices=list(FETCHERS), default=None)
    ap.add_argument("--test-llm", action="store_true", help="prove the LLM key works, then exit")
    ap.add_argument("--harvest", action="store_true",
                    help="refresh channel style data (STYLE_CHANNELS) and print the report, then exit")
    ap.add_argument("--allow-repeat", action="store_true",
                    help="ignore dedupe (repost something on purpose, e.g. after a failed state save)")
    args = ap.parse_args()

    if args.test_llm:
        await llm_selftest()
        return

    print(f"[suite] v{VERSION} · cadence 3/day · rotation · quality gate · digest")

    bot_token = os.getenv("BOT_TOKEN", "").strip()
    channel_target = (
        os.getenv("TARGET_CHANNEL_ID", "").strip() or os.getenv("TARGET_CHANNEL_USERNAME", "").strip()
    )
    channel_username = os.getenv("TARGET_CHANNEL_USERNAME", "").strip() or "@yourchannel"
    bot_username = os.getenv("BOT_USERNAME", "").strip()
    max_posts = int(os.getenv("MAX_POSTS_PER_RUN", "1") or "1")

    aff_url, aff_text = os.getenv("AFFILIATE_URL", "").strip(), os.getenv("AFFILIATE_BUTTON_TEXT", "").strip()
    if not aff_url or any(b in aff_url.lower() for b in ("example.com", "your_id", "your-id")):
        aff_url = aff_text = ""

    # ---- digest mode needs no scraping -----------------------------------
    if args.digest:
        history = load_history()
        text = build_digest(history, channel_username, bot_username)
        if not text:
            print("[digest] nothing posted in the last 7 days — skipping")
            return
        if not args.dry_run and (not bot_token or not channel_target):
            raise SystemExit("Missing BOT_TOKEN / TARGET_CHANNEL_ID")
        chat_id = None if args.dry_run else await resolve_channel_http(bot_token, channel_target)
        await send(bot_token, chat_id, text, [[{"text": "🎁 Free AI Vault", "url": f"https://t.me/{bot_username.lstrip('@')}?start=vault"}]] if bot_username else [], args.dry_run)
        print("[digest] posted ✅")
        return

    # ---- normal post ------------------------------------------------------
    if not args.dry_run:
        if not bot_token:
            raise SystemExit("Missing BOT_TOKEN in repo secrets")
        if not channel_target:
            raise SystemExit("Missing TARGET_CHANNEL_ID / TARGET_CHANNEL_USERNAME")
        channel_id = await resolve_channel_http(bot_token, channel_target)
        print(f"[channel] {channel_target} -> {channel_id}")
    else:
        channel_id = "@dryrun"

    public_handle = _public_channel_handle(channel_username)
    channel_share_url = f"https://t.me/{public_handle}" if public_handle else ""

    global STYLE_BRIEF
    if args.harvest or STYLE_CHANNELS:
        from modules import style_harvest
        data = {}
        if args.harvest:
            print(f"[style] harvesting {', '.join(STYLE_CHANNELS) or '(no channels set)'} …")
            data = await style_harvest.harvest(STYLE_CHANNELS)
            if not args.dry_run:
                style_harvest.save(data)
        elif not style_harvest.is_fresh(STYLE_MAX_AGE_HOURS):
            print("[style] refreshing channel style data …")
            try:
                data = await style_harvest.harvest(STYLE_CHANNELS)
                style_harvest.save(data)
            except Exception as exc:
                print(f"[style] harvest failed ({exc.__class__.__name__}) — using cached data")
                data = style_harvest.load()
        else:
            data = style_harvest.load()

        for ch in data.get("channels", []):
            print(f"[style] @{ch['channel']}: {ch.get('posts', 0)} posts · median {ch.get('median_views', '?')} views")
        for sk in data.get("skipped", []):
            print(f"[style] skipped {sk['channel']}: {sk['reason']}")
        STYLE_BRIEF = data.get("brief", "")
        if STYLE_BRIEF:
            print(f"[style] brief loaded ({len(STYLE_BRIEF)} chars)")
        if args.harvest:
            print()
            print(STYLE_BRIEF or "[style] no brief — not enough readable posts yet")
            return

    history = load_history()

    # double-trigger guard: Cloudflare dispatches, GitHub's cron may also fire
    if history and not args.allow_repeat and not args.digest:
        try:
            last = dt.datetime.fromisoformat(history[-1]["ts"])
            if last.tzinfo is None:
                last = last.replace(tzinfo=dt.timezone.utc)
            mins = (dt.datetime.now(dt.timezone.utc) - last).total_seconds() / 60
            if mins < MIN_MINUTES_BETWEEN_POSTS:
                print(f"[guard] last post was {mins:.0f} min ago (< {MIN_MINUTES_BETWEEN_POSTS}) — "
                      f"skipping to avoid a double post (use --allow-repeat to override)")
                return
        except Exception:
            pass

    seen = load_seen()
    if args.allow_repeat:
        print(f"[dedupe] --allow-repeat: ignoring {len(seen)} seen keys")
        seen = set()
    else:
        recovered = recent_history_keys(history) - seen
        if recovered:
            print(f"[dedupe] recovered {len(recovered)} key(s) from history — "
                  f"seen file was stale, so state saving has been failing")
        seen |= recovered
    items, primary = await discover(args.force_source)
    print(f"[source] primary={primary} · candidates={len(items)}")
    if not items:
        print("[fatal] no items discovered — nothing to post")
        return

    posted = 0
    failed = 0
    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            for item in items:
                canon_key = canonical_repo_key(item.url)
                if item.item_key in seen or (canon_key and canon_key in seen):
                    print(f"[skip] {item.title}: already posted")
                    continue

                ok, reason = passes_quality(item)
                if not ok:
                    print(f"[skip] {item.title}: {reason}")
                    continue

                # one API call, only for the item we're about to publish
                if item.source.startswith("github") and item.title.count("/") == 1:
                    if not await has_readme(item.title, client):
                        print(f"[skip] {item.title}: no README")
                        continue

                if LLM_PROVIDER:
                    item.summary, item.who_for = await summarize(item)
                    if item.summary:
                        print(f"[llm] {item.summary[:70]}…")

                html_text = format_telegram_post(item, channel_username)
                sent_resp = await send(
                    bot_token,
                    channel_id,
                    html_text,
                    build_keyboard(item, bot_username, (aff_text, aff_url), share_target=channel_share_url),
                    args.dry_run,
                )

                # Once Telegram gives us the message_id, point the Share button directly
                # at this channel post so forwards send friends straight to the channel.
                msg_id = (sent_resp.get("result") or {}).get("message_id")
                if not args.dry_run and public_handle and isinstance(msg_id, int):
                    post_url = f"https://t.me/{public_handle}/{msg_id}"
                    await update_reply_markup(
                        bot_token,
                        channel_id,
                        msg_id,
                        build_keyboard(item, bot_username, (aff_text, aff_url), share_target=post_url),
                    )

                seen.add(item.item_key)
                if canon_key:
                    seen.add(canon_key)
                history.append(
                    {
                        "key": item.item_key,
                        "title": item.title,
                        "url": item.url,
                        "stars": item.stars,
                        "stars_int": item.stars_int,
                        "language": item.language,
                        "source": item.source,
                        "summary": item.summary,
                        "description": item.description,
                        "ts": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                    }
                )
                posted += 1
                # Never say "posted" when nothing was sent: this exact
                # ambiguity is what made a dry run look like a live post.
                print(("[dry-run] would post: " if args.dry_run else "[posted] ") + item.title)

                if posted >= max_posts:
                    break
    except Exception as exc:
        failed += 1
        msg = str(exc).replace(bot_token, "***") if bot_token else str(exc)
        print(f"[error] run stopped early ({exc.__class__.__name__}: {msg}) — "
              f"state of the {posted} successful post(s) will still be saved")
    finally:
        if not args.dry_run:
            save_seen(seen)
            save_history(history)
            print(f"[state] saved seen={len(seen)} history={len(history)}")
        if posted == 0 and not args.dry_run:
            print("::warning::no post published this run — check the [skip]/[source] lines above")
    if args.dry_run:
        print(f"[done] dry-run: would_post={posted} · nothing sent · nothing saved")
    else:
        print(f"[done] posted={posted} · seen={len(seen)} · history={len(history)}")


if __name__ == "__main__":
    asyncio.run(main())
