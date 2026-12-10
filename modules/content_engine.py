import html
import re
from dataclasses import dataclass
import httpx
from bs4 import BeautifulSoup

AI_KEYWORDS = {
    "ai", "llm", "gpt", "agent", "agents", "rag", "ollama", "mcp", "openai",
    "claude", "anthropic", "deepseek", "qwen", "llama", "mistral", "diffusion",
    "tts", "whisper", "voice", "vision", "ocr", "prompt", "embedding", "vector",
    "neural", "transformer", "fine-tune", "finetune", "copilot", "cursor", "automation",
    "langchain", "llamaindex", "vllm", "comfyui", "open-source", "inference", "chatbot",
}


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


def _matches_ai_niche(text: str) -> bool:
    tokens = set(re.findall(r"[a-z0-9\-]+", text.lower()))
    if tokens & AI_KEYWORDS:
        return True
    lowered = text.lower()
    return any(kw in lowered for kw in ("machine learning", "deep learning", "text-to-", "local ai"))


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
            )
        )
        if len(items) >= limit:
            break

    return items


async def fetch_fresh_github_ai_repos(limit: int = 5) -> list[DiscoveredItem]:
    """
    Uses GitHub's free unauthenticated public search API to find brand-new
    fast-rising AI / agent / MCP repositories with high star velocity.
    """
    api_url = (
        "https://api.github.com/search/repositories"
        "?q=(llm+OR+ai-agent+OR+mcp+OR+rag+OR+local-ai)+stars:>80"
        "&sort=updated&order=desc&per_page=15"
    )
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "AIRadarBot/1.0"}
    items: list[DiscoveredItem] = []

    async with httpx.AsyncClient(timeout=20.0) as client:
        resp = await client.get(api_url, headers=headers)
        if resp.status_code != 200:
            return []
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
            )
        )
        if len(items) >= limit:
            break

    return items


async def fetch_hackernews_ai_gems(limit: int = 4) -> list[DiscoveredItem]:
    """
    Queries the 100% free Algolia Hacker News API for 'Show HN' AI tools & repos.
    """
    api_url = (
        "https://hn.algolia.com/api/v1/search_by_date"
        "?query=%22Show%20HN%22%20(AI%20OR%20LLM%20OR%20Open%20Source)"
        "&tags=story&numericFilters=points>25&hitsPerPage=10"
    )
    items: list[DiscoveredItem] = []

    async with httpx.AsyncClient(timeout=20.0) as client:
        resp = await client.get(api_url)
        if resp.status_code != 200:
            return []
        data = resp.json()

    for hit in data.get("hits", []):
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
            )
        )
        if len(items) >= limit:
            break

    return items


def format_telegram_post(item: DiscoveredItem, channel_username: str) -> str:
    """
    Formats a discovered repo or AI tool into a clean, high-retention Telegram HTML post.
    """
    safe_title = html.escape(item.title)
    safe_desc = html.escape(item.description)
    safe_lang = html.escape(item.language)
    safe_stars = html.escape(item.stars)
    safe_channel = html.escape(channel_username)

    if item.source.startswith("github"):
        badge = "🔥 <b>TRENDING FREE AI REPO</b>"
        stats_line = f"⭐ <b>Stars:</b> {safe_stars}"
        if item.stars_today:
            stats_line += f" (<i>+{html.escape(item.stars_today)}</i>)"
        stats_line += f"  |  💻 <b>Stack:</b> {safe_lang}"
    else:
        badge = "🚀 <b>NEW DEV TOOL / SHOW HN</b>"
        stats_line = f"📈 <b>Traction:</b> {safe_stars}  |  🏷 <b>Type:</b> {safe_lang}"

    return (
        f"{badge}\n\n"
        f"📦 <b><a href=\"{html.escape(item.url)}\">{safe_title}</a></b>\n\n"
        f"💡 <b>What it does:</b>\n{safe_desc}\n\n"
        f"{stats_line}\n\n"
        f"🔗 <b>Repo / Link:</b> {html.escape(item.url)}\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"🧠 <i>Daily Free AI Repos &amp; Dev Tips → {safe_channel}</i>"
    )
