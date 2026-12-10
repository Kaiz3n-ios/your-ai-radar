# 🚀 AI Radar & Viral Telegram Growth Suite — Runs 24/7 for $0

An all-in-one, ban-safe growth & monetization engine built for an **AI tips, free tools & trending GitHub repos** Telegram community.

Force-adding members burns money on SIMs/proxies and gets channels shadowbanned. This suite instead combines **3 organic engines** — and since your own PC isn't online 24/7, Engines 1 & 2 are designed to run **on GitHub's and Cloudflare's free servers** while your antiX laptop is switched off.

> **Live already?** Go to [`LAUNCH_KIT.md`](LAUNCH_KIT.md) — bio, pinned post, referral test, first 7 days, monetization triggers.

> **New here?** Read [`DEPLOY_FREE_24_7.md`](DEPLOY_FREE_24_7.md) — the step-by-step cloud setup (GitHub Actions + Cloudflare Workers, no credit card).

---

## 🧩 What's Inside

### 1. Engine 1 — AI Repo & Dev-Tool Radar
`modules/content_engine.py` + `cloud_runner.py`
- Scrapes **GitHub Trending**, **GitHub's public Search API** and **Hacker News (`Show HN`)** for fast-rising free AI repos, local LLMs, MCP servers and dev tools — **no paid API keys**.
- Deduplicates so you never post the same repo twice (SQLite locally, `data/seen_cloud.json` in the cloud).
- **1-Click Approval Mode:** drafts land in your DM with `[✅ Approve & Post]` / `[🗑 Skip]` buttons — or auto-post on schedule (`APPROVAL_MODE=false`).
- Every post carries your **Vault button** + **affiliate monetization button**.
- ☁️ **`cloud_runner.py` + `.github/workflows/auto_radar.yml`** run it on GitHub's servers every 4 hours — free, 24/7, your PC off.

### 2. Engine 2 — Viral Referral & Vault Gatekeeper Bot
`modules/referral_bot.py` (local, polling) · `cloudflare-worker/worker.js` (☁️ 24/7, webhook)
- Every channel post links to *"🎁 Unlock the Free AI Vault"*.
- On `/start` the bot mints a **unique invite link** (`createChatInviteLink`) for that user.
- Tracks real `chat_member` joins, blocks duplicate leave/rejoin gaming, updates `/stats` + `/leaderboard`, and **auto-DMs the Vault the instant the Nth friend joins**.
- ☁️ The Cloudflare Worker version needs **no always-on PC**: 100,000 requests/day free, no credit card.

### 3. Engine 3 — Safe MTProto Niche Keyword Listener (optional)
`keyword_listener.py`
- A **single read-only account** (`Telethon`) watches public AI/Python/OSS groups for high-intent questions (*"free repo for…"*, *"open source alternative to…"*, *"local llm"*).
- Alerts arrive in your **Saved Messages** with a jump link, so you reply helpfully and people click the channel link in your bio. Read-only — it can't post anywhere.

### 🎁 The Vault (your lead magnet)
`ULTIMATE_AI_VAULT.md` + `vault/index.html`
- **132 genuinely free resources**: local LLM runtimes, free LLM API tiers, agent frameworks, free coding copilots, RAG/vector DBs, image/video/audio models, prompt libraries, self-hosted SaaS replacements and free 24/7 hosting.
- `vault/index.html` is a standalone dark-mode page (inline CSS/JS, instant search, zero external assets) — host it free on GitHub Pages or Cloudflare Pages and set it as `VAULT_REWARD_URL`.
- Regenerate both files from one source with `python3 build_vault.py`.

---

## 🐧 Install on antiX / Debian (native `.deb`)

```bash
sudo apt update
sudo apt install ./ai-telegram-growth-suite_1.0.0_all.deb
```

The package installs to `/opt/ai-telegram-growth-suite`, creates an isolated `.venv` (no PEP-668 breakage), pulls `python3-venv` + `tmux`, and adds an `airadar` command:

```bash
airadar preview    # test the scraper now (no keys needed)
airadar channel    # resolve + print your channel's numeric ID
airadar verify     # prove token + channel + admin rights actually work
airadar config     # edit .env in nano
airadar start      # run Engines 1+2 in the background via tmux
airadar logs       # attach to live logs (Ctrl+B then D to detach)
airadar listener   # optional Engine 3 login + listener
airadar stop       # stop the background bot
```

antiX uses **SysVinit/runit, not systemd** — that's why the runner uses `tmux` instead of a systemd unit.

### Prefer running from a folder instead?

```bash
unzip ai-telegram-growth-suite.zip && cd ai-telegram-growth-suite
./setup_antix.sh     # apt deps + .venv + .env
./start_bot.sh       # background
./stop_bot.sh        # stop
```

---

## ⚡ Quick Start (Cloud, 30 minutes, $0)

1. **Publish the Vault:** push `vault/index.html` to a repo, enable GitHub Pages → `https://<you>.github.io/ai-vault/`.
2. **Engine 1 (24/7):** push this folder to a private GitHub repo, add the secrets
   `BOT_TOKEN`, `BOT_USERNAME`, `TARGET_CHANNEL_ID`, `TARGET_CHANNEL_USERNAME`,
   `AFFILIATE_URL`, `AFFILIATE_BUTTON_TEXT` under *Settings → Secrets → Actions*, then run the
   **24/7 Auto AI Repo Radar** workflow once to test.
3. **Engine 2 (24/7):** `cd cloudflare-worker && wrangler deploy`, then open
   `/setup-webhook?key=YOUR_WEBHOOK_SECRET` in a browser.
4. **Telegram setup:** make the bot a channel **admin** with *Post messages* and *Invite users via link*.
   You do **not** need the numeric channel ID — `TARGET_CHANNEL_ID=@YourChannel` is resolved
   automatically. Need the number anyway? `python3 get_channel_id.py @YourChannel --write`
   (see [`CHANNEL_ID_AND_GITHUB.md`](CHANNEL_ID_AND_GITHUB.md)).

Full click-by-click instructions, limits and troubleshooting: **[`DEPLOY_FREE_24_7.md`](DEPLOY_FREE_24_7.md)**.

### Local-only Quick Start

```bash
cd ai-telegram-growth-suite
pip install -r requirements.txt      # or python3 -m venv .venv
cp .env.example .env                 # fill in your values
python preview_live_feed.py          # verify scraping works, no keys needed
python main.py                       # Engines 1 + 2 (send /scan to your bot for drafts)
python keyword_listener.py           # optional Engine 3
```

---

## 💰 Monetization Playbook

| Milestone | Best stream | How this suite automates it |
| :--- | :--- | :--- |
| **Day 1 (0–1k subs)** | **GPU / cloud / AI SaaS affiliates** (RunPod, Vast.ai, Hostinger, ElevenLabs…) | Set `AFFILIATE_BUTTON_TEXT` + `AFFILIATE_URL`; every post carries a *"⚡ Deploy this repo in 1 click"* button. |
| **500+ subs** | **Free Vault → $9–$19 Pro pack** | Vault unlocks after N referrals (free tier). Add a Gumroad/Lemon Squeezy link at the top of `vault/index.html` for the paid tier. |
| **1k+ subs** | **Telegram Ad Revenue Sharing** | Enable in Channel Settings → Telegram pays a revenue share on ads shown. |
| **2.5k+ subs** | **Sponsored posts ($40–$150 each)** | Put *"📩 Sponsored tool launch: @YourHandle"* in the bio; list on Telega.io / Collaborator.pro. |
| **Any size** | **Done-for-you builds** | Your `airadar` setup is a product — sell "Telegram growth bot installed" for $150–500. |

The six-channel breakdown with realistic numbers is also inside the Vault page itself.

---

## 🔒 Safety notes

- No mass-adding, no scraping of private chats, no automated DMs to strangers — that's what gets accounts banned.
- Engine 3 uses **one** account, read-only, human-paced. Run it for short sessions.
- All credentials live in `.env` (local) or GitHub/Cloudflare secrets (cloud) — never commit them.
- `data/` holds only public repo IDs and referral counters. No personal data beyond what Telegram sends the bot.

---

## 📁 Layout

```
├── .github/workflows/auto_radar.yml   # ☁️ free 24/7 cron for Engine 1
├── cloudflare-worker/
│   ├── worker.js                      # ☁️ 24/7 referral + Vault bot (webhook)
│   └── wrangler.toml                  # KV binding + vars
├── vault/index.html                   # your Vault landing page (132 tools)
├── ULTIMATE_AI_VAULT.md               # markdown version / Gist / Notion
├── build_vault.py                     # regenerates both Vault files
├── verify_setup.py                    # end-to-end check: token, channel, admin rights
├── set_secrets.sh                     # store token+channel privately (chmod 600, git-ignored)
├── preflight.sh                       # blocks pushing a bot token to GitHub
├── get_channel_id.py                  # find your channel id from @username or a forward
├── CHANNEL_ID_AND_GITHUB.md           # channel-ID + git push walkthrough
├── cloud_runner.py                    # Engine 1 entrypoint for GitHub Actions
├── main.py                            # local orchestrator (Engines 1 + 2)
├── keyword_listener.py                # Engine 3 (Telethon, read-only)
├── preview_live_feed.py               # zero-key scraper test
├── modules/                           # content_engine · referral_bot · database
├── setup_antix.sh / start_bot.sh / stop_bot.sh
└── DEPLOY_FREE_24_7.md                # the cloud deployment guide
```
