import datetime as dt
import html
import os
import re
from dataclasses import dataclass
import httpx
from bs4 import BeautifulSoup

HN_MIN_POINTS = int(os.getenv("HN_MIN_POINTS", "25"))
HN_HITS_PER_PAGE = int(os.getenv("HN_HITS_PER_PAGE", "10"))

AI_KEYWORDS = {
    "ai", "llm", "gpt", "agent", "agents", "rag", "ollama", "mcp", "openai",
    "claude", "anthropic", "deepseek", "qwen", "llama", "mistral", "gemini",
    "diffusion", "tts", "whisper", "voice", "vision", "ocr", "prompt",
    "embedding", "vector", "neural", "transformer", "fine-tune", "finetune",
    "copilot", "cursor", "codex", "automation", "langchain", "llamaindex",
    "vllm", "comfyui", "open-source", "inference", "chatbot", "reasoning",
    "multimodal", "workflow", "eval", "evals", "coding-agent",
}

_GITHUB_REPO_RE = re.compile(
    r"^https?://(?:www\.)?github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+?)(?:\.git)?(?:/.*|\?.*|#.*)?$",
    re.I,
)


def canonical_repo_key(url: str) -> str:
    """Return 'gh:owner/repo' (lowercased) when url points to a GitHub repo, else ''."""
    m = _GITHUB_REPO_RE.match(str(url or "").strip())
    if not m:
        return ""
    owner, repo = m.group(1).lower(), m.group(2).lower()
    if owner in {"topics", "trending", "explore", "marketplace", "settings", "features", "search"}:
        return ""
    return f"gh:{owner}/{repo}"


@dataclass
class DiscoveredItem:
    item_key: str
    source: str          # "github_trending" | "github_search" | "hackernews"
    title: str
    description: str
    url: str
    stars: str
    language: str
    stars_today: str = ""
    stars_int: int = 0          # numeric stars (or HN points) — used by the quality filter
    created_at: str = ""        # ISO date the repo/story was created — freshness gate
    summary: str = ""           # LLM-written 1-2 lines (optional)
    who_for: str = ""           # LLM-written "who it's for" tag (optional)



def _gh_headers() -> dict:
    """GitHub API headers; uses GITHUB_TOKEN when present (60/hr -> 5,000/hr)."""
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "AIRadarBot/1.0"}
    token = os.getenv("GITHUB_TOKEN", "").strip()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def _stars_to_int(text: str) -> int:
    """'15,187' -> 15187, '12.5k' -> 12500, '1.2M' -> 1200000, 'N/A' -> 0.

    The naive `re.sub(r"[^0-9]", "", ...)` version turned "12.5k" into 125 and
    silently failed the MIN_STARS gate on popular repos.
    """
    raw = str(text or "").strip().replace(",", "").replace("\u00a0", "")
    match = re.match(r"^([0-9]*\.?[0-9]+)\s*([kmb]?)", raw, re.I)
    if not match:
        return 0
    try:
        num = float(match.group(1))
    except ValueError:
        return 0
    mult = {"k": 1_000, "m": 1_000_000, "b": 1_000_000_000}.get(match.group(2).lower(), 1)
    return int(num * mult)


def _matches_ai_niche(text: str) -> bool:
    tokens = set(re.findall(r"[a-z0-9\-]+", text.lower()))
    if tokens & AI_KEYWORDS:
        return True
    lowered = text.lower()
    return any(kw in lowered for kw in ("machine learning", "deep learning", "text-to-", "local ai", "speech-to-text"))


async def fetch_github_trending(limit: int = 8) -> list[DiscoveredItem]:
    """
    Scrapes GitHub Trending page directly (100% free, zero API key needed)
    and filters for AI / LLM / Dev-tool repositories.
    """
    url = "https://github.com/trending?since=daily"
    headers = {
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/126.0 Safari/537.36"
    }
    items: list[DiscoveredItem] = []

    async with httpx.AsyncClient(timeout=20.0, follow_redirects=True) as client:
        resp = await client.get(url, headers=headers)
        resp.raise_for_status()

    soup = BeautifulSoup(resp.text, "html.parser")
    for article in soup.select("article.Box-row"):
        h2 = article.select_one("h2 a")
        if not h2 or not h2.get("href"):
            continue

        repo_slug = h2["href"].strip("/")  # owner/repo
        repo_url = f"https://github.com/{repo_slug}"

        desc_el = article.select_one("p")
        description = desc_el.get_text(" ", strip=True) if desc_el else "Useful open-source developer repository."

        lang_el = article.select_one("[itemprop='programmingLanguage']")
        language = lang_el.get_text(strip=True) if lang_el else "Open Source"

        star_links = article.select("a.Link--muted")
        stars = star_links[0].get_text(strip=True) if star_links else "N/A"
        stars_int = _stars_to_int(stars)

        today_el = article.select_one("span.d-inline-block.float-sm-right")
        stars_today = today_el.get_text(" ", strip=True) if today_el else ""

        combined_text = f"{repo_slug} {description} {language}"
        if not _matches_ai_niche(combined_text):
            continue

        items.append(
            DiscoveredItem(
                item_key=f"gh:{repo_slug.lower()}",
                source="github_trending",
                title=repo_slug,
                description=description,
                url=repo_url,
                stars=stars,
                language=language,
                stars_today=stars_today,
                stars_int=stars_int,
            )
        )
        if len(items) >= limit:
            break

    return items


async def fetch_fresh_github_ai_repos(limit: int = 5, max_age_days: int = 120) -> list[DiscoveredItem]:
    """
    Uses GitHub's free unauthenticated public search API to find brand-new
    fast-rising AI / agent / MCP repositories with high star velocity.
    """
    # `sort=updated` with no `created:` filter returns repos from 2019 that
    # merely got a commit today — announcing those as "new" in December is a lie.
    cutoff = (dt.date.today() - dt.timedelta(days=max_age_days)).isoformat()
    api_url = (
        "https://api.github.com/search/repositories"
        f"?q=(llm+OR+ai-agent+OR+mcp+OR+rag+OR+local-ai)+stars:>80+created:>{cutoff}"
        "&sort=stars&order=desc&per_page=20"
    )
    headers = _gh_headers()
    items: list[DiscoveredItem] = []

    async with httpx.AsyncClient(timeout=20.0) as client:
        resp = await client.get(api_url, headers=headers)
        if resp.status_code != 200:
            raise RuntimeError(f"GitHub Search API HTTP {resp.status_code}")
        data = resp.json()

    for repo in data.get("items", []):
        slug = repo.get("full_name", "")
        desc = repo.get("description") or "Open-source AI toolkit."
        stars = f"{repo.get('stargazers_count', 0):,}"
        lang = repo.get("language") or "Multi-lang"
        url = repo.get("html_url", f"https://github.com/{slug}")

        items.append(
            DiscoveredItem(
                item_key=f"gh:{slug.lower()}",
                source="github_search",
                title=slug,
                description=desc,
                url=url,
                stars=stars,
                language=lang,
                stars_int=int(repo.get("stargazers_count", 0) or 0),
                created_at=(repo.get("created_at") or "")[:10],
            )
        )
        if len(items) >= limit:
            break

    return items


async def fetch_hackernews_ai_gems(limit: int = 4, max_age_days: int = 7) -> list[DiscoveredItem]:
    """
    Queries the 100% free Algolia Hacker News API for 'Show HN' AI tools & repos.
    Uses `tags=show_hn` without a broken boolean query string (Algolia treats
    parentheses/OR literally inside `query=` with quoted phrases, returning 0 hits).
    """
    cutoff = int((dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=max_age_days)).timestamp())
    per_page = max(HN_HITS_PER_PAGE, 30)
    api_url = (
        "https://hn.algolia.com/api/v1/search"
        "?tags=show_hn"
        f"&numericFilters=points>{HN_MIN_POINTS},created_at_i>{cutoff}"
        f"&hitsPerPage={per_page}"
    )
    items: list[DiscoveredItem] = []

    async with httpx.AsyncClient(timeout=20.0) as client:
        resp = await client.get(api_url)
        if resp.status_code != 200:
            raise RuntimeError(f"Hacker News API HTTP {resp.status_code}")
        data = resp.json()

    hits = data.get("hits", [])
    top_points = max((hit.get("points") or 0 for hit in hits), default=0)

    for hit in hits:
        story_url = hit.get("url") or f"https://news.ycombinator.com/item?id={hit.get('objectID')}"
        title = hit.get("title", "").replace("Show HN:", "").strip()
        points = hit.get("points", 0)
        comments = hit.get("num_comments", 0)

        if not _matches_ai_niche(f"{title} {story_url}"):
            continue

        items.append(
            DiscoveredItem(
                item_key=f"hn:{hit.get('objectID')}",
                source="hackernews",
                title=title,
                description=f"Trending community launch on Hacker News ({comments} dev comments).",
                url=story_url,
                stars=f"{points} pts",
                language="Show HN Launch",
                stars_int=int(points or 0),
                created_at=(hit.get("created_at") or "")[:10],
            )
        )
        if len(items) >= limit:
            break

    print(f"[hn] {len(hits)} raw hits (top {top_points} pts); {len(items)} after niche filter")
    return items


def build_hashtags(item: DiscoveredItem) -> str:
    """Return 3-4 clean searchable Telegram hashtags for discovery."""
    tags: list[str] = ["#AI", "#OpenSource"]
    blob = f"{item.title} {item.description} {item.summary} {item.language}".lower()

    topic_map = [
        (("agent", "agents", "agentic"), "#AIAgents"),
        (("mcp",), "#MCP"),
        (("rag", "vector"), "#RAG"),
        (("ollama", "local", "gguf", "llama.cpp"), "#LocalAI"),
        (("tts", "voice", "whisper", "speech", "audio"), "#VoiceAI"),
        (("copilot", "cursor", "codex", "coding", "code editor"), "#CodingAI"),
        (("ocr", "vision", "image", "video", "diffusion", "comfyui"), "#GenAI"),
    ]
    for keywords, tag in topic_map:
        if any(k in blob for k in keywords) and tag not in tags:
            tags.append(tag)
            break

    if item.source == "hackernews":
        tags.append("#ShowHN")
    else:
        lang = re.sub(r"[^A-Za-z0-9]", "", item.language or "")
        if lang and lang.lower() not in {"opensource", "multilang", "showhnlaunch"}:
            tags.append(f"#{lang}")
        else:
            tags.append("#GitHub")

    return " ".join(tags[:4])


def format_telegram_post(item: DiscoveredItem, channel_username: str) -> str:
    """
    Formats a discovered repo or AI tool into a clean, high-retention Telegram HTML post.
    Uses an LLM summary when available, otherwise the repo description.
    Includes searchable hashtags and rotates the footer CTA (1 in 3 asks for a forward).
    """
    safe_title = html.escape(item.title)
    body = (item.summary or item.description or "").strip()
    # Telegram hard-caps a message at 4096 chars and returns 400 above it, which
    # would fail the whole post. Truncate the body, never the structure.
    MAX_BODY = 700
    if len(body) > MAX_BODY:
        body = body[: MAX_BODY - 1].rstrip() + "…"
    safe_desc = html.escape(body)
    safe_who = html.escape(item.who_for)
    safe_lang = html.escape(item.language)
    safe_stars = html.escape(item.stars)
    safe_channel = html.escape(channel_username)
    hashtags = build_hashtags(item)

    if item.source.startswith("github"):
        badge = "🔥 <b>TRENDING FREE AI REPO</b>"
        stats_line = f"⭐ <b>Stars:</b> {safe_stars}"
        if item.stars_today:
            stats_line += f" (<i>+{html.escape(item.stars_today)}</i>)"
        stats_line += f"  |  💻 <b>Stack:</b> {safe_lang}"
    else:
        badge = "🚀 <b>NEW DEV TOOL / SHOW HN</b>"
        stats_line = f"📈 <b>Traction:</b> {safe_stars}  |  🏷 <b>Type:</b> {safe_lang}"

    who_line = f"👤 <b>Who it's for:</b> {safe_who}\n\n" if safe_who else ""

    # Rotate the CTA deterministically per item so it varies but never repeats randomly
    cta_options = [
        f"🧠 <i>Daily Free AI Repos &amp; Dev Tips → {safe_channel}</i>",
        f"🧠 <i>Daily Free AI Repos → {safe_channel}</i>\n📤 <i>Forward to a dev friend who'd use this</i>",
        f"🧠 <i>More free AI tools daily → {safe_channel}</i>",
    ]
    footer = cta_options[sum(map(ord, item.item_key)) % len(cta_options)]

    return (
        f"{badge}\n\n"
        f"📦 <b><a href=\"{html.escape(item.url)}\">{safe_title}</a></b>\n\n"
        f"💡 <b>What it does:</b>\n{safe_desc}\n\n"
        f"{who_line}"
        f"{stats_line}\n\n"
        f"🔗 <b>Repo / Link:</b> {html.escape(item.url)}\n"
        f"{hashtags}\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"{footer}"
    )
