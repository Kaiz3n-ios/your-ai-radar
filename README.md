# AI Radar — Free Open-Source AI Repo Radar & 132-Tool Vault

[![Telegram Channel](https://img.shields.io/badge/Telegram-@yourairadar-26A5E4?logo=telegram&logoColor=white)](https://t.me/yourairadar)
[![Vault Bot](https://img.shields.io/badge/Bot-@yourairadarbot-4ade9b?logo=telegram&logoColor=black)](https://t.me/yourairadarbot?start=vault)
[![Free AI Vault](https://img.shields.io/badge/Free%20AI%20Vault-132%20Tools-5b8cff)](https://kaiz3n-ios.github.io/your-ai-radar/)
[![RSS Feed](https://img.shields.io/badge/RSS-Daily%20Drops-f2c45a?logo=rss&logoColor=black)](https://kaiz3n-ios.github.io/your-ai-radar/feed.xml)

A free, self-hosted Telegram radar for fast-rising open-source AI projects. AI Radar watches GitHub Trending, GitHub's public Search API, and Hacker News (`Show HN`), filters for AI/LLM/dev-tool relevance, deduplicates across runs (including canonical GitHub repo URLs on a branch-protection-safe `radar-state` branch), and publishes one post at a time. It runs on GitHub Actions or a Cloudflare Worker cron, so an always-on machine isn't required.

- **Live Telegram Channel:** [https://t.me/yourairadar](https://t.me/yourairadar) (3 fresh AI repos daily + Sunday digest)
- **Live Vault Bot:** [https://t.me/yourairadarbot](https://t.me/yourairadarbot?start=vault)
- **Live Free AI Vault (SEO directory + RSS + `llms.txt`):** [https://kaiz3n-ios.github.io/your-ai-radar/](https://kaiz3n-ios.github.io/your-ai-radar/) ([`ULTIMATE_AI_VAULT.md`](ULTIMATE_AI_VAULT.md))

Optional components add a referral-gated AI Vault and a read-only keyword listener.

## What's included

**Engine 1 — repo radar.** `modules/content_engine.py` + `cloud_runner.py` fetch candidates from three sources, apply a quality gate (stars, description length, freshness, README presence), and format a Telegram HTML post with searchable hashtags, a post-level share button (driving forwards back to the channel), and unlock buttons. Cloud dedupe state is persisted to the dedicated `radar-state` branch so PR-only branch protection on `main` never blocks state updates; `data/seen_cloud.json` acts as seed state and SQLite handles local runs. The local `main.py` orchestrator also supports an approval mode that sends drafts to your DM before posting; the cloud runner posts automatically.

**Engine 2 — referral & Vault bot.** `modules/referral_bot.py` (local polling) or `cloudflare-worker/worker.js` (webhook) mints per-user invite links, tracks verified joins, and unlocks the Vault after a configurable number of invites. The Worker version needs no always-on machine.

**Engine 3 — keyword listener (optional).** `keyword_listener.py` uses a single read-only Telethon account to watch public AI/Python/OSS groups for high-intent questions and alerts you to reply manually. It cannot post.

**The Vault & SEO assets.** `ULTIMATE_AI_VAULT.md` and `vault/` (`index.html`, `robots.txt`, `sitemap.xml`, `feed.xml`, `llms.txt`, `og-image.svg`) contain 132 free resources plus the latest daily radar drops; regenerate everything with `python3 build_vault.py`.

## Requirements

- Python 3.11 or newer
- `httpx` and `beautifulsoup4` for scraping
- `python-dotenv` for optional local `.env` loading
- `telethon` only if you use Engine 3
- Node.js/npm only to deploy the Cloudflare Worker
- A Telegram bot token and a channel where the bot is an administrator

## Quick start

### Cloud (recommended)

1. Clone or fork this repository and enable GitHub Actions.
2. Add repository secrets: `BOT_TOKEN`, `BOT_USERNAME`, and either `TARGET_CHANNEL_ID` or `TARGET_CHANNEL_USERNAME`. Optionally add `AFFILIATE_URL` and `AFFILIATE_BUTTON_TEXT`.
3. Run the **24/7 Auto AI Repo Radar** workflow once with `mode: auto`. The optional `source` input (`auto`, `trending`, `search`, `hn`) forces a specific source for a test run; `auto` keeps the normal rotation.
4. Deploy the Worker (`cd cloudflare-worker && npx wrangler deploy`) and register the Telegram webhook.
5. Add the bot to the channel as an administrator with *Post messages* and *Invite users via link*.

The step-by-step cloud guide is [`DEPLOY_FREE_24_7.md`](DEPLOY_FREE_24_7.md); channel-ID resolution is covered in [`CHANNEL_ID_AND_GITHUB.md`](CHANNEL_ID_AND_GITHUB.md).

### Local (any OS)

```bash
git clone https://github.com/Kaiz3n-ios/your-ai-radar.git
cd your-ai-radar
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python preview_live_feed.py   # verify scraping works, no keys needed
python main.py               # Engines 1 + 2
```

## Configuration

| Variable | Purpose |
| :--- | :--- |
| `BOT_TOKEN` | Telegram bot token from @BotFather |
| `BOT_USERNAME` | Bot username without `@`, used for vault buttons |
| `TARGET_CHANNEL_ID` | Numeric channel ID (e.g. `-100…`) |
| `TARGET_CHANNEL_USERNAME` | Public channel username; either this or the numeric ID is required |
| `GITHUB_TOKEN` | Optional; raises the GitHub Search API rate limit |
| `LLM_PROVIDER`, `GROQ_API_KEY`, `GEMINI_API_KEY` | Optional LLM summaries; unset means plain descriptions |
| `AFFILIATE_URL`, `AFFILIATE_BUTTON_TEXT` | Optional affiliate button appended to posts |
| `MIN_STARS`, `MAX_REPO_AGE_DAYS` | Quality-gate tuning |
| `MIN_MINUTES_BETWEEN_POSTS` | Minimum gap between posts (default 90) |
| `STYLE_CHANNELS` | Comma-separated channels whose post style informs formatting |
| `APPROVAL_MODE`, `ADMIN_USER_ID` | Local approval workflow; cloud runs post automatically |
| `VAULT_REWARD_URL` | Optional; defaults to the Worker's `/vault` page |

See `.env.example` for the full set.

## How it works

Candidate sources rotate deterministically (`trending` → `search` → `trending` → `hn`), with the primary source tried first and the others used as fallback when it yields nothing. Each candidate passes a quality gate; duplicates are skipped using `data/seen_cloud.json`; one post is sent per run by default. A Sunday digest summarizes the week's post history. The Cloudflare Worker handles Telegram webhooks and referral events independently of the posting schedule.

## Deployment

### GitHub Actions

`.github/workflows/auto_radar.yml` runs the scraper on a schedule (three times daily, plus a Sunday digest). Manual runs are available from the Actions tab; `mode` selects a normal post or digest, and `source` optionally overrides the rotation for a single run.

### Cloudflare Worker

`cloudflare-worker/worker.js` implements the referral bot, webhook handling, and the `/vault` page. Deploy with `npx wrangler deploy` from the `cloudflare-worker` directory, then register the webhook using the `WEBHOOK_SECRET` you set.

### Optional `.deb` package (Debian-family)

The `.deb` is optional and not needed for cloud deployment. Build one with `./build_deb.sh`; it installs to `/opt/ai-telegram-growth-suite`, provides `/usr/bin/airadar` (`start`, `stop`, `restart`, `status`, `logs`, `doctor`, `listener`, `version`), and registers an init service for SysVinit/runit systems. antiX is one supported example; the package does not use systemd, so on systemd distributions run from source or adapt the service scripts.

## Security

Credentials are read from environment variables and never committed; `.env` is gitignored and only `.env.example` is tracked. In CI they live in GitHub Actions secrets and Cloudflare secrets. The cloud runner masks the Telegram bot token in error output, because HTTP client errors can embed the full request URL. Report vulnerabilities privately using the instructions in [`SECURITY.md`](SECURITY.md).

## Troubleshooting

- **`401` / `403` from Telegram** — the bot token is wrong, revoked, or the bot lacks channel-admin rights.
- **Channel not found** — confirm the bot is in the channel and that `TARGET_CHANNEL_ID` or `TARGET_CHANNEL_USERNAME` matches; `python3 get_channel_id.py @YourChannel` resolves a public channel's numeric ID.
- **No posts on schedule** — GitHub's own `schedule` trigger is best-effort; the Cloudflare Worker cron (or an external cron) is the reliable dispatch path. Check the Worker's `/cron-selftest` and `/cron-run` endpoints.
- **HN slot posts a GitHub repo instead** — expected fallback behavior when the HN query returns no qualifying stories; the log line `[source] primary=hn produced no items — falling back to others` confirms it.

## Project layout

```
├── .github/workflows/auto_radar.yml   # scheduled + manual posting workflow
├── cloudflare-worker/
│   ├── worker.js                      # referral bot, webhook, /vault
│   └── wrangler.toml                  # KV binding + vars (reference config)
├── vault/index.html                   # Vault landing page (132 tools)
├── ULTIMATE_AI_VAULT.md               # markdown version of the Vault
├── build_vault.py                     # regenerates both Vault files
├── cloud_runner.py                    # Engine 1 entrypoint for GitHub Actions
├── main.py                            # local orchestrator (Engines 1 + 2)
├── keyword_listener.py                # Engine 3 (Telethon, read-only)
├── preview_live_feed.py               # zero-key scraper test
├── modules/                           # content_engine · referral_bot · database
├── tests/                             # unit and consistency tests
├── SECURITY.md                        # vulnerability reporting policy
├── LICENSE                            # MIT
└── DEPLOY_FREE_24_7.md                # cloud deployment guide
```

## License

MIT — see [`LICENSE`](LICENSE).
