# ☁️ Run 24/7 for $0 — Even With No Home Internet

Your antiX PC does **not** need to stay online. Everything below runs on someone else's
free servers and keeps working while your laptop is switched off.

| Piece | Runs on | Free allowance | Needs your PC on? |
|---|---|---|---|
| Engine 1 — AI repo auto-poster | GitHub Actions (cron) | 2,000 min/month | ❌ No |
| Engine 2 — Referral / Vault bot | Cloudflare Workers + KV | 100,000 req/day | ❌ No |
| Vault landing page | GitHub Pages / Cloudflare Pages | unlimited bandwidth | ❌ No |
| Engine 3 — keyword listener (optional, personal use) | your PC via Telethon | — | ✅ Yes (only when you run it) |

Total monthly cost: **$0.00**. No credit card needed for any of the three.

---

## Part 1 — Vault page (5 minutes)

1. Create a GitHub repo named `ai-vault` (public).
2. Upload the contents of the `vault/` folder, renaming `vault/index.html` → `index.html` at the repo root.
3. Repo **Settings → Pages → Source: Deploy from a branch → `main` / `/ (root)` → Save**.
4. Wait ~1 minute. Your page is live at:
   `https://<your-username>.github.io/ai-vault/`

Put that URL into `VAULT_REWARD_URL` everywhere below — that's what buyers unlock.

> Prefer your own domain? Add it in Pages → Custom domain, and point a CNAME at
> `<username>.github.io`. Free TLS is automatic.

---

## Part 2 — Engine 1: AI repo auto-poster on GitHub Actions (10 minutes)

This is the part that replaces "running the bot 24/7 on my PC".

1. Create a **private** GitHub repo, e.g. `ai-radar` (private repos get 2,000 free
   Actions minutes/month; public repos are unlimited but expose your code).
2. Upload the whole `ai-telegram-growth-suite` folder into it, keeping the hidden
   `.github/workflows/` directory (drag-and-drop the folder into the GitHub web uploader,
   or from antiX terminal):
   ```bash
   cd ~/ai-telegram-growth-suite
   git init && git add -A && git commit -m "init ai radar"
   git remote add origin https://github.com/<you>/ai-radar.git
   git push -u origin main
   ```
3. Repo **Settings → Secrets and variables → Actions → New repository secret**. Add:

   | Secret name | Value |
   |---|---|
   | `BOT_TOKEN` | your BotFather token, e.g. `8123456789:AAH...` |
   | `BOT_USERNAME` | your bot's username, e.g. `@MyAiRadarBot` |
   | `TARGET_CHANNEL_ID` | `@MyAIChannel` ← the username is enough (auto-resolved) |
   | `TARGET_CHANNEL_USERNAME` | e.g. `@MyAIChannel` |
   | `AFFILIATE_URL` | your affiliate / product link |
   | `AFFILIATE_BUTTON_TEXT` | e.g. `🚀 Get a $4 VPS for your AI bot` |

4. Make your bot an **admin** of the channel with *Post messages* permission.
5. Repo **Actions** tab → enable workflows → open **24/7 Auto AI Repo Radar** →
   **Run workflow** to test immediately.

From then on it fires **every 4 hours** on GitHub's servers, posts one fresh AI repo,
and remembers what it already posted (`data/seen_cloud.json` is committed back
automatically). Change the schedule in `.github/workflows/auto_radar.yml`:

```yaml
  schedule:
    - cron: "15 */4 * * *"   # every 4h  → use "15 */8 * * *" for 3 posts/day
```

> **No numeric channel ID needed.** `TARGET_CHANNEL_ID` accepts `@MyAIChannel`, a bare
> username, or a `t.me` link — the code calls `getChat` once and caches the real `-100…` id.
> If you still want the number, run `python3 get_channel_id.py @MyAIChannel --write`.
> Full walkthrough: [`CHANNEL_ID_AND_GITHUB.md`](CHANNEL_ID_AND_GITHUB.md).

**Want DM-approval instead of auto-posting?** Set `TARGET_CHANNEL_ID` to your own
user ID — the bot DMs you the post and you forward it to the channel with one tap.

---

## Part 3 — Engine 2: 24/7 referral bot on Cloudflare Workers (15 minutes)

Free plan, no card. Node and npm are all you need on antiX.

```bash
# one-time tooling
sudo apt install -y nodejs npm
sudo npm install -g wrangler

cd ~/ai-telegram-growth-suite/cloudflare-worker
wrangler login                                   # opens browser, free account

# create the free KV store and copy the returned id
wrangler kv namespace create REFERRAL_KV
# → paste that id into wrangler.toml ([[kv_namespaces]] id = "...")

# secrets (never committed to git)
wrangler secret put BOT_TOKEN            # BotFather token
wrangler secret put WEBHOOK_SECRET       # any random string, e.g. mysecret_9921
wrangler secret put TARGET_CHANNEL_ID    # @MyAIChannel  (username is fine)

# edit the [vars] block in wrangler.toml first: channel username, invites, vault URL
wrangler deploy
```

`wrangler deploy` prints a URL like
`https://airadar-referral-bot.<your-subdomain>.workers.dev`.

Now register the webhook **once**, by opening this in any browser:

```
https://airadar-referral-bot.<your-subdomain>.workers.dev/setup-webhook?key=YOUR_WEBHOOK_SECRET
```

You should see `"ok": true` plus `"channel": {"ok": true, "numeric_id": "-100…"}` — that
`numeric_id` *is* your channel id, resolved for you. That's it — `/start`, `/stats`, `/leaderboard`, invite-link
generation, join tracking and Vault unlocking now run 24/7 on Cloudflare's edge.

### Final Telegram setup (required for join tracking)

1. Add the bot to your channel as **admin** with *Invite users via link* permission.
2. Turn **off** the bot's privacy-invasion-free... just make sure the bot stays admin —
   `chat_member` updates require admin rights, that's how joins get counted.
3. Test: `/start` in the bot → tap **Share** → join with the link from a second account →
   you should get a "someone just joined!" DM.

Change the reward threshold any time:

```bash
cd cloudflare-worker
sed -i 's/REQUIRED_INVITES = "3"/REQUIRED_INVITES = "5"/' wrangler.toml
wrangler deploy
```

---

## Part 4 — What still runs on your antiX PC

Only the optional **Engine 3 keyword listener** (reads niche Telegram groups for people
asking "any free AI tools?" and DMs the leads to *your own* Saved Messages).

```bash
airadar listener      # interactive Telegram login, then Ctrl+C to stop
```

It's single-account, human-paced, read-only, and can't post anywhere — so it's safe to
run from home internet for 20 minutes a day. It does **not** need to be always-on.

---

## Cost & limits cheat sheet

| Limit | Free cap | What happens past it |
|---|---|---|
| GitHub Actions | 2,000 min/mo (private) | jobs skip until next month — 4-hourly runs use ~2 min each (~360 min/mo) |
| Cloudflare Workers | 100k req/day | Telegram messages are ~1 req each; fine below ~50k users/day |
| Cloudflare KV | 100k reads + 1k writes/day | upgrade only if you go viral |
| GitHub Pages | 100 GB/mo bandwidth | static page, effectively unlimited for this size |

Total: **$0/month** with comfortable headroom.

---

## Troubleshooting

| Symptom | Fix |
|---|---|
| Actions run says `Missing BOT_TOKEN` | secret name typo — must match exactly, case-sensitive |
| `Bad Request: chat not found` | wrong `TARGET_CHANNEL_ID`, or bot isn't a channel admin |
| Webhook never fires | re-open `/setup-webhook?key=...`; check `WEBHOOK_SECRET` matches |
| Referrals never count | bot isn't channel admin, or `TARGET_CHANNEL_ID` doesn't match the channel |
| `wrangler deploy` asks to pay | you picked a paid feature — KV + Workers on free plan need no card |
| Duplicate posts | `data/seen_cloud.json` not committed — check the last workflow step succeeded |
