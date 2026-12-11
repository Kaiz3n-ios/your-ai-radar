# ✅ Do This Now — Browser Only, No Terminal, No Placeholders Left

Everything below is clicks in a browser. All placeholders you asked about are listed in
**§4** with what to do about each — most no longer exist because I removed the need for them.

---

## §1. `https://your-github-username.github.io/ai-vault/` — yes, it was a placeholder

It was **only a comment** in `worker.js` and a default in `wrangler.toml` (a file you never
touch, since you deploy in the dashboard). But it was a real trap: if `VAULT_REWARD_URL` were
left unset, the bot's "unlock" message could point at `github.com/trending`.

**Fixed properly — you no longer need GitHub Pages, or your username, at all:**

The Worker now **serves the Vault page itself** at:

```
https://airadar-referral-bot.YOUR-SUBDOMAIN.workers.dev/vault
```

* `VAULT_REWARD_URL` can stay **completely unset** — messages then automatically use
  `<your-worker-url>/vault`.
* If you ever paste a placeholder there, the code detects `example.com` / `your-username` and
  silently falls back to `/vault` instead of shipping a dead link.
* The Vault page's "Join" button now reads your channel from `TARGET_CHANNEL_USERNAME`
  at request time — so it says **Join @yourairadar**, never a hardcoded guess.
* One deploy, one host, one URL. No second service to keep in sync.

> Optional later: if you *want* a pretty domain for the vault, set `VAULT_REWARD_URL` to it.
> Nothing breaks either way.

---

## §2. `AFFILIATE_BUTTON_TEXT` / `AFFILIATE_URL` — what to put there

**Short answer: leave both empty for now.** Empty = the button is not added at all.
That's intentional and safe.

It was dangerous before: I had `example.com/?ref=your_id` sitting in the template, and if you'd
copied that into your secrets, every post would carry a **broken monetization button**.
I added a hard guard — any URL containing `example.com`, `your_id`, `yoursite` or
`affiliate_link` is now treated as "not configured" and dropped. Verified:

```
placeholder URL -> affiliate_enabled: False
real URL        -> affiliate_enabled: True
empty URL       -> affiliate_enabled: False
```

### When you do have something real, in order of how easy it is to get

| Option | Example value | Approval needed? |
|---|---|---|
| **Your own bot CTA** (easiest, zero approval) | `AFFILIATE_BUTTON_TEXT=🎁 Get the Pro Vault (300+ tools)` · `AFFILIATE_URL=https://t.me/yourairadarbot?start=pro` | none |
| **Your own product** | `https://yourname.gumroad.com/l/ai-vault-pro` | none (Gumroad/Paystack take a cut) |
| **Affiliate you're actually approved for** | RunPod / Vast.ai / Hostinger referral link | yes — some require a website or audience proof |

Don't invent a commission link. A button that 404s costs you trust faster than no button.
When you have one, add it in **two** places: GitHub secret `AFFILIATE_URL` +
`AFFILIATE_BUTTON_TEXT`, and (if you want it in bot messages) Cloudflare Worker variables.

---

## §3. GitHub Actions shows no workflows — here's exactly why

Perfectly normal, and you didn't do anything wrong. The Actions tab shows
*"start a new workflow / choose from templates"* whenever `.github/workflows/` is missing.
The browser drag-and-drop uploader **skips dot-folders**, so `auto_radar.yml` never arrived.

`yaml.safe_load()` on the file confirms it's valid (`jobs: post-trending-ai-repos`,
`cron: 15 */4 * * *`, `permissions: contents: write`) — it only needs to get into the repo.

### Fix (60 seconds, browser only)

1. Repo → **Actions** tab → click **"set up a workflow yourself"**
   (it appears in the middle of the page under *Get started with GitHub Actions*).
2. The editor opens with `.github/workflows/main.yml`. Change the filename to
   **`auto_radar.yml`** (the path box at the top of the editor).
3. Delete everything in the editor, then paste the **entire** contents of
   `ai-telegram-growth-suite/.github/workflows/auto_radar.yml` from your unzipped folder.
4. **Commit changes** → *Commit directly to the `main` branch* → **Commit changes**.

Now the Actions tab lists **"24/7 Auto AI Repo Radar"** in the left sidebar.
Click it → **Run workflow** → **Run workflow** (green button).

Same trick for the other dot-file, `.gitignore` → **Add file → Create new file** →
name it `.gitignore` → paste:

```
.env
.env.*
!.env.example
*.session
data/
*.db
__pycache__/
.venv/
```

---

## §4. Full placeholder audit — every single one, and what to do

I grepped every shipped file for `your-`, `example.com`, `PASTE_`, `@YourAIChannel`,
`REPLACE_WITH`, `123456789`, `your-username`. Here is the complete list:

| # | File | Placeholder | Action for you |
|---|---|---|---|
| 1 | `.env.example` | `BOT_TOKEN=123456789:REPLACE_WITH...` | **Template only.** Never uploaded. Ignore. |
| 2 | `.env.example` | `ADMIN_USER_ID=123456789` | Template only. Set it to your numeric Telegram user ID. |
| 3 | `.env.example` | `TARGET_CHANNEL_ID=@YourAIChannel` | Template only. Set it to your channel's numeric ID or username. |
| 4 | `.env.example` | `BOT_USERNAME=YourAiRadarBot` | Template only. Yours: `yourairadarbot`. |
| 5 | `.env.example` | `AFFILIATE_*` | **Now blank by default** (see §2). |
| 6 | `wrangler.toml` | `id = "PASTE_YOUR_KV_NAMESPACE_ID_HERE"` | **Ignore** — that file is only for terminal (`wrangler`) deploys. You use the dashboard. |
| 7 | `wrangler.toml` | `@YourAIChannel`, vault URL | Ignore, same reason. |
| 8 | `worker.core.js` header | comment examples (`-1001234567890` etc.) | Comments. No effect. |
| 9 | `worker.core.js` | `env.TARGET_CHANNEL_USERNAME \|\| "@YourAIChannel"` | **Removed** — was a silent fallback that could build a link to a nonexistent channel. Now: no username = no channel button, and `/health` flags it. |
| 10 | `worker.core.js` | `env.VAULT_REWARD_URL \|\| "https://github.com/trending"` | **Removed** — now falls back to your own `/vault` page. |
| 11 | `worker.core.js` | `"Unauthorized: pass ?key=YOUR_WEBHOOK_SECRET"` | Message text only. Ironic but intentional — it tells you the parameter name. |
| 12 | `config.py` | `VAULT_REWARD_URL` default `https://example.com/vault` | **Guarded** — placeholder values fall back to `/vault`. |
| 13 | `config.py` | affiliate defaults | **Guarded** by `affiliate_enabled`. |
| 14 | `preview_live_feed.py` | `"@YourAIChannel"` fallback | Only if `.env` is missing; yours is set, so it prints `@yourairadar`. |
| 15 | `get_channel_id.py`, `set_secrets.sh`, `verify_setup.py`, `main.py` | `REPLACE_WITH`, `123456789` | These are **detectors** — they look *for* placeholders to warn you. Correctly left in. |
| 16 | `vault/index.html` | `__CHANNEL_URL__` / `__CHANNEL_HANDLE__` | Intentional tokens, replaced at request time with `https://t.me/yourairadar`. Verified: 0 tokens left in the served page. |
| 17 | `preflight.sh` | example token in a regex | Detector, not a value. |

**Net result: zero placeholders you must fill.** The only values needed are the ones you
already gave me, plus the KV binding name.

### Two things still "unknown" — and they're fine

| Thing | Status |
|---|---|
| Your GitHub username | **No longer needed** (Vault is served by the Worker). |
| Your Worker subdomain | Generated by Cloudflare on deploy; you paste it into the browser once. |

---

## §5. Do it in this order

### Step A — repo (5 min)

1. <https://github.com/new> → name `ai-radar` → **Public** (free unlimited Actions minutes;
   safe because `.env` is not in the zip and tokens live in encrypted secrets) → **Create**.
2. **uploading an existing file** → drag in the **contents** of `ai-telegram-growth-suite/`
   → **Commit changes**.
3. Add `.gitignore` and `.github/workflows/auto_radar.yml` using §3.

### Step B — secrets (2 min) → first post

**Settings → Secrets and variables → Actions → New repository secret:**

| Name | Value |
|---|---|
| `BOT_TOKEN` | your token (`9013261458:…`) |
| `BOT_USERNAME` | `yourairadarbot` |
| `TARGET_CHANNEL_ID` | `<your-channel-id>` |
| `TARGET_CHANNEL_USERNAME` | `@yourairadar` |

Skip `AFFILIATE_*` entirely (see §2). Skip `VAULT_REWARD_URL` — the Worker provides `/vault`.

Then **Actions → 24/7 Auto AI Repo Radar → Run workflow**. ~60 s later a real post lands in
**Your Ai Radar**.

### Step C — Cloudflare Worker (10 min)

1. <https://dash.cloudflare.com> → free account.
2. **Storage & Databases → KV → Create** → name `REFERRAL_KV`.
3. **Compute (Workers) → Create → Workers → Start with Hello World** → name
   `airadar-referral-bot` → **Deploy**.
4. **Edit code** → delete all → paste the whole of `cloudflare-worker/worker.js`
   (**126 KB** — it has the Vault page built in) → **Deploy**.
5. **Settings → Bindings → Add → KV Namespace** → variable name **`REFERRAL_KV`** →
   select `REFERRAL_KV` → save.
6. **Settings → Variables and Secrets**, add as **Text**:
   `TARGET_CHANNEL_ID` = `<your-channel-id>` ·
   `TARGET_CHANNEL_USERNAME` = `@yourairadar` ·
   `REQUIRED_INVITES` = `3` ·
   `VAULT_REWARD_TITLE` = `The Ultimate Free AI Vault (132 tools)`
   Add as **Secret**:
   `BOT_TOKEN` = your token · `WEBHOOK_SECRET` = `<your-webhook-secret>`
7. **Deploy** again.

### Step D — turn it on and prove it (2 min)

Open these three URLs in order (replace `YOUR-SUBDOMAIN`):

1. `https://airadar-referral-bot.YOUR-SUBDOMAIN.workers.dev/health`
   → must show `"ok": true`. If not, `issues` lists exactly what's missing. **No guessing.**
2. `https://…/vault` → your 132-tool page, with a **Join @yourairadar** button.
3. `https://…/setup-webhook?key=<your-webhook-secret>`
   → `"ok": true`, `"numeric_id": "<your-channel-id>"`, `"description": "Webhook was set"`.

Then in Telegram, from a **second account**: `/start` → get your invite link → join the channel
with it → your main account gets *"🙌 Someone just joined via your link! 1/3"*.

---

## §6. What "production" means here (the honest caveats)

* **GitHub disables scheduled workflows after 60 days with no repo activity.** If your posts
  silently stop, open the repo and click *Run workflow* once — or push any commit. Free and
  normal for cron workflows on free accounts.
* **GitHub cron is best-effort** — runs can drift by 5–20 min at busy times. Fine for content.
* **Telegram retries webhooks** if your Worker returns non-200. The code returns `ok` for
  everything it handles, so duplicates are already prevented by the `joined:<user_id>` key.
* **KV writes are capped at 1,000/day free.** Each `/start` is 1–2 writes; that's ~500 new
  users/day. You will not hit it before you have a real audience.
* **Rotate the token you pasted here.** @BotFather → `/revoke` → paste the new one into
  GitHub secrets and the Worker secret. The old one is in this chat's history.

---

## §7. "Update your Wrangler configuration…" banner — not a problem

That banner in the Cloudflare dashboard is an offer, not an error. It means: *"you changed
settings in the UI; may I write them into a `wrangler.toml` so CLI deploys match?"*

* You deploy by **pasting code in the dashboard** → the banner is irrelevant. **Dismiss it.**
* The **only** case where it matters: if you later run `wrangler deploy` from a terminal with a
  stale `wrangler.toml`, that file wins and can overwrite your dashboard settings (variables
  vanish → `/health` goes red). The `wrangler.toml` in the zip has been updated with your real
  values so this can't silently bite you.
* `VAULT_REWARD_URL` is deliberately absent from it — the Worker serves `/vault` itself.

## §8. What is `https://…/setup-webhook?key=<your-webhook-secret>`?

It's a **one-time switch that tells Telegram where to deliver your bot's updates.**
Nothing else. Break it down:

| Part | Meaning |
|---|---|
| `https://airadar-referral-bot.YOUR-SUBDOMAIN.workers.dev` | your Worker's address |
| `/setup-webhook` | a route inside `worker.js` that calls Telegram's `setWebhook` API |
| `?key=<your-webhook-secret>` | proof it's you — must equal the `WEBHOOK_SECRET` variable you set |

**Open it once** in a browser. Expected reply:

```json
{"ok": true, "webhookUrl": "https://…/webhook",
 "channel": {"ok": true, "numeric_id": "<your-channel-id>"},
 "vault_url": "https://…/vault",
 "telegram_response": {"ok": true, "description": "Webhook was set"}}
```

* Without it, Telegram doesn't know your Worker exists → `/start` gets **no reply at all**
  (your bot just sits silent). With it, replies are instant.
* **Safe to open again** — it's idempotent, and it always registers *its own* domain, so even
  someone who guessed your key can't redirect updates elsewhere.
* Re-run it **only** if you: change the Worker URL, change `WEBHOOK_SECRET`, delete the Worker,
  or see `/start` stop responding.
* Confirm from outside: `https://api.telegram.org/bot<TOKEN>/getWebhookInfo` → `"url"` should be
  your `/webhook`.

## §9. Re-uploading to the same repo — yes, same repo, no new repo needed

GitHub never "refuses" a re-upload because the repo exists. It only complains if you try to
**add a file whose exact path already exists** ("file already exists"). So:

| What you want | Do this |
|---|---|
| Add files that aren't there yet (e.g. the 2 dot-files) | **Add file → Upload files / Create new file** |
| Change an existing file | Open the file → **pencil icon** → edit → **Commit changes** |
| Replace many files at once | **Add file → Upload files** and keep the *same* filenames — GitHub overwrites them silently when dragging into an existing folder |
| Start completely fresh | Delete the repo (Settings → bottom → Delete) and re-create it — **not necessary** |

Reality check for your situation: your repo already has the code. The only missing pieces were
`.gitignore` and `.github/workflows/auto_radar.yml` (§3). Nothing else needs re-uploading — the
Worker doesn't even live in the repo, it lives on Cloudflare.

## §10. Testing whether terminal `git` still works — yes, one command

I added **`test_git.sh`**. It's read-only: no commits, no pushes, no config changes.

```bash
cd ~/ai-telegram-growth-suite      # or wherever you unzipped it
chmod +x test_git.sh
./test_git.sh yourgithubname/ai-radar
```

It checks, in order: git installed → your name/email set → github.com reachable →
SSH key (if any) → saved HTTPS credentials → and finally a real `git ls-remote` against your
repo with prompts disabled (so it can't hang waiting for a password).

What the output means:

| Result | Meaning |
|---|---|
| `✅ repository reachable and credentials accepted` | git works; a push will succeed |
| `⚠️ no valid credentials stored` | git works, auth expired → new token (below) |
| `❌ cannot reach github.com` | network/DNS issue, not git |
| `❌ repo not found` | typo, or repo doesn't exist yet |

### If it says credentials expired (likely after 1–2 years)

GitHub killed password auth in 2021 — you need a **Personal Access Token**:

1. <https://github.com/settings/tokens> → *Tokens (classic)* → **Generate new token (classic)**
2. Note: `antiX laptop` · Expiration: `90 days` · Scope: ✅ **repo**
3. **Generate token** → copy it (starts `ghp_…`, shown once)
4. On antiX:
   ```bash
   git config --global credential.helper store
   git config --global user.name  "your name"
   git config --global user.email "you@example.com"
   cd ~/ai-telegram-growth-suite
   git init && git add -A && git commit -m "AI Radar suite"
   git branch -M main
   git remote add origin https://github.com/YOURNAME/ai-radar.git
   git push -u origin main      # username = your GitHub name, password = PASTE TOKEN
   ```

`./preflight.sh` first — it refuses to let you push a file containing a bot token.

> **Do not `git add .env`.** It's already in `.gitignore`, and `preflight.sh` will catch it.

---

## §11. Your repo is PRIVATE — what that changes

Nothing breaks. Three things to know:

| Concern | Verdict |
|---|---|
| **GitHub Actions minutes** | Private repos get **2,000 free min/month**. 4-hourly runs use ~2 min each ≈ **360 min/month**. ✅ Plenty. (Public would be unlimited, but not needed.) |
| **GitHub Pages** | Not available on private repos without a paid plan — **irrelevant**, the Vault is served by your Worker at `/vault`. That's exactly why I removed the Pages step. |
| **Secrets** | Same place: Settings → Secrets and variables → Actions. Encrypted, never visible in logs, never in the repo. |

The Vault URL (`https://…workers.dev/vault`) is **public by design** — strangers must be able to
open it to unlock it. Your *code* stays private. That's the right split.

### Sync the latest files in one command (you have terminal git now)

```bash
# 1. unzip the latest ai-telegram-growth-suite.zip somewhere, e.g. ~/Downloads
# 2. from inside your clone:
cd ~/your-ai-radar
/path/to/ai-telegram-growth-suite/sync_into_repo.sh ~/Downloads/ai-telegram-growth-suite
```

It shows a diff first, asks to confirm, and **never copies `.env`, `.venv` or `data/`** —
verified: dot-folders (`.github/`, `.gitignore`) go in, secrets do not.

Then:

```bash
./preflight.sh      # refuses to push a file containing a bot token
git add -A && git commit -m "sync latest AI Radar suite" && git push
```

### Prove the repo is ready

```bash
./verify_repo.sh
```

Checks the workflow is *tracked* (not just present on disk), that `worker.js` is the 126 KB built
version, that `.env` is untracked, and that no token-shaped string is in any tracked file.
Ends with `🎯 Repo side looks READY.` or lists exactly what's wrong.

---

## §12. `/start` is silent but the webhook says "Webhook was set"

Your live Worker: **`https://<your-worker-subdomain>.workers.dev`**

The webhook being registered proves three things already: the Worker's `BOT_TOKEN` is valid
(`setWebhook` was called *with* it), the secret matches, and Telegram knows where to deliver.
So the failure is **inside the Worker**, and there are only three realistic causes.

### First: answer to "is it because I'm using the same account?"

**No.** The bot replies to whoever sends `/start`, including you. Being the channel owner changes
nothing. (The one account-specific exception: if you ever **blocked** the bot, Telegram returns
`403 bot was blocked by the user` — you'd simply never see a message. Unblock in the bot's
profile → *Unblock*.)

### Do these three URL checks, in this order

**1. Worker health** — the decisive one:

```
https://<your-worker-subdomain>.workers.dev/health
```

| What you see | Meaning | Fix |
|---|---|---|
| `"ok": true` | config is complete | go to step 2 |
| `503` + `"KV binding REFERRAL_KV is missing"` | `/start` throws before replying → **silence** | Settings → Bindings → add KV, name `REFERRAL_KV`, then **Deploy** |
| `503` + `"BOT_TOKEN is missing"` etc. | a variable/secret vanished (usually not re-deployed after adding) | add it, click **Deploy**, re-check |

**2. Can the bot DM you at all?** Open (with your *current* token):

```
https://api.telegram.org/bot<YOUR_CURRENT_TOKEN>/sendMessage?chat_id=<your-user-id>&text=hello
```

* Message arrives → token + sendMessage are fine, so the bug is Worker logic → step 3
* `403 bot was blocked by the user` → unblock the bot
* `401 Unauthorized` → the Worker holds an old token → update the Secret, Deploy, re-run
  `/setup-webhook?key=<your-webhook-secret>`

**3. What does Telegram think of the last delivery?**

```
https://api.telegram.org/bot<YOUR_CURRENT_TOKEN>/getWebhookInfo
```

* `"pending_update_count": 3` and rising → the Worker keeps failing; `last_error_message` says why
* `"last_error_message": "Wrong response from the webhook: 500 Internal Server Error"` → a bug in
  the handler; the new build (§ below) makes the message specific
* `"url": ""` → webhook lost (Worker redeployed to a new URL?) → re-run `/setup-webhook`

> One caveat about the **old** build you pasted: it ignored `sendMessage` failures and returned
> `"ok"` anyway. So a silent failure could look like success. That's fixed now.

### Re-deploy once to get loud, specific errors

`worker.js` is now **127 KB** and wraps the whole update handler in a try/catch. Any failure
becomes `500 worker error: <exact reason>`, which then shows up in `getWebhookInfo` —
so the next `/start` tells you the truth instead of nothing.

Paste the new `cloudflare-worker/worker.js` into the Worker → **Deploy** → send `/start` →
check `getWebhookInfo`. Verified against a mocked Telegram API:

| Scenario | Result |
|---|---|
| healthy `/start` | `200 ok`, invite link + 2 buttons sent ✅ |
| sendMessage rejected (401) | `500 worker error: sendMessage failed for <your-user-id>: Unauthorized (401)` |
| KV binding missing | `500 Config error: KV binding REFERRAL_KV is missing (Settings -> Bindings)` |
| wrong secret header | `403 Forbidden` |

Every failure is now self-describing. Nothing is silent.

---

## §13. `/selftest` — the route that names the failure

`pending_update_count: 0` + no `last_error_message` means your Worker answered **200** to
Telegram. Yet no reply arrives. Combined with a bot DM test that *did* arrive, that points to
one specific chain:

> the Worker's stored `BOT_TOKEN` is the **revoked** token (the one you rotated after pasting it
> in chat), while the token you pasted into the browser test is the **current** one.
> The old build swallowed the `401` and returned `ok` — so Telegram saw success and kept quiet.

`/selftest` proves it in one click. After pasting the new `worker.js` and hitting **Deploy**:

```
https://<your-worker-subdomain>.workers.dev/selftest?key=<your-webhook-secret>&chat=<your-user-id>
```

It runs the exact `/start` sequence — resolve channel → `createChatInviteLink` → KV write/read →
send you a DM — and reports each step. Verified outputs:

| Situation | What `/selftest` returns |
|---|---|
| everything correct | `"verdict": "all steps passed"`, and you receive a DM |
| **Worker holds the revoked token** | `"sendMessage ... description": "Unauthorized"` (401) → update the Secret, **Deploy**, retry |
| bot lost admin rights | `"Bad Request: not enough rights to manage chat invite links"` → re-add bot as admin with *Invite users via link* |
| you blocked the bot | `"Forbidden: bot was blocked by the user"` → Unblock in the bot profile |
| wrong key | `401 Unauthorized — pass ?key=YOUR_WEBHOOK_SECRET` |

It also **revokes** the invite link it creates, so your channel's invite list doesn't fill up
with test links.

---

## §14. "It shows the status page instead" — you're on an OLD build

The big blue card (`🚀 AI Radar Referral Bot … All required settings present`) is the **fallback
page**. Before build 1.2.4, *any* unknown path returned it, which made a missing route look
identical to a working one. That was my bug, not yours.

From build **1.2.4** the Worker tells the truth:

| URL | Old behaviour | New behaviour |
|---|---|---|
| `/version` | fallback page | `{"build":"1.2.4","routes":[...]}` |
| `/selftest?...` | fallback page | runs the `/start` sequence, returns JSON |
| `/typo` | fallback page 🤐 | `404 {"error":"unknown route /typo", hint: "the DEPLOYED worker.js is older…"}` |

### So: how do I know my paste actually deployed?

Open **`/version`**. That is the whole test.

* `{"build":"1.2.4"}` → new code is live ✅
* status page or 404 mentioning an older build → the paste didn't take. Do it again, carefully:
  1. Open `cloudflare-worker/worker.js` (131 KB) in a text editor on your machine
  2. **Ctrl+A**, **Ctrl+C**
  3. Cloudflare → your Worker → **Edit code** → click in the editor → **Ctrl+A** → **Delete**
  4. **Ctrl+V** → **Deploy** (top-right; saving alone is not deploying)
  5. Refresh `/version`

`/health` now also reports `"build": "1.2.4"`, so a screenshot of `/health` answers it too.

---

## §15. Phase 2 batch — what changed and what it means for you

Six changes, one commit. All verified by dry-runs against the live GitHub/HN APIs.

### 1. Cadence: 6/day → 3/day  ✅ do this, it's the biggest single win

```yaml
- cron: "0 4,10,16 * * *"    # 07:00 / 13:00 / 19:00 East Africa Time
- cron: "0 17 * * 0"         # Sunday 20:00 EAT — weekly digest
```

GitHub cron is UTC. 6 posts/day on a small channel causes mutes; 3 at human hours doesn't.

### 2. Source rotation (was: Trending always won)

Posts now rotate **Trending → Search → Trending → Hacker News** on a deterministic daily slot,
with the other sources as fallback if the primary returns nothing. Before this, `Search` and
`HN` were dead weight — Trending is always first, so it always won.

### 3. Quality gate

Skips a repo when:

| Rule | Default | Env var |
|---|---|---|
| fewer than N stars (GitHub) | 300 | `MIN_STARS` |
| fewer than N points (Show HN) | 40 | `MIN_STARS_HN` |
| description shorter than N chars | 25 | `MIN_DESC_CHARS` |
| no README on the repo | — | (auto) |
| title looks like `test`, `todo`, `wip`, `experiment` | — | (auto) |

> **Bug found by the dry run:** every repo was skipped as "no README" — including `unsloth`.
> Cause: GitHub's unauthenticated limit is 60 req/hour, returns `403`, and I was treating any
> non-200 as "no README". Fixed: only `404` means no README, and the workflow now passes
> `GITHUB_TOKEN` so the limit is 5,000/hour.

### 4. LLM summaries (optional, free tier)

Set `LLM_PROVIDER=groq` + `GROQ_API_KEY` (or `gemini` + `GEMINI_API_KEY`) as repo secrets and each
post gains a rewritten 1–2 line summary plus a **"👤 Who it's for"** line, because raw GitHub
descriptions are thin (`"Autonomous Hacking Agent for Red Team"`). No key → clean fallback to the
description, no crash. Verified: `[llm] GROQ_API_KEY missing — skipping summaries`.

### 5. Share button on every post

`📂 Open Repo` · **`📤 Share`** · `🎁 Unlock the Free AI Vault` — a 1-tap share button forwards far
better than a text CTA. The footer text CTA also rotates (1 in 3 posts says *"Forward to a dev
friend"*), so it doesn't become wallpaper.

### 6. Sunday digest

`--digest` reads `data/history_cloud.json` (last 100 posts with metadata), keeps the last 7 days,
sorts by stars, and posts a **top-5 roundup**. Verified output:

```
🗞 THIS WEEK IN FREE AI
1. unslothai/unsloth — ⭐ 15,485
   Fine-tunes LLMs 2x faster using 70% less VRAM.
...
📤 Forward this roundup to a dev friend
```

An item 30 days old was correctly excluded.

### How to roll this out

```bash
cd ~/your-ai-radar
~/Downloads/ai-telegram-growth-suite/sync_into_repo.sh ~/Downloads/ai-telegram-growth-suite
./preflight.sh
git add -A && git commit -m "phase 2: 3x/day cadence, rotation, quality gate, LLM summaries, share button, digest"
git push
```

Then in **Settings → Secrets → Actions**, optionally add:

| Secret | Value |
|---|---|
| `LLM_PROVIDER` | `groq` (or `gemini`) |
| `GROQ_API_KEY` | free key from console.groq.com |

`GITHUB_TOKEN` needs nothing — the workflow passes it automatically.

Test without posting anything:

```bash
python3 cloud_runner.py --dry-run                 # shows the exact post it would send
python3 cloud_runner.py --digest --dry-run        # shows the roundup
python3 cloud_runner.py --dry-run --force-source hn   # try a specific source
```

---

## §16. Auth: SSH (your setup) vs HTTPS

You have git configured over **SSH**, which means: **no token, no password, no PAT.** Clone with
the `git@github.com:` URL instead of `https://`. That's the entire fix — the
`Invalid username or token` error came from git trying HTTPS with a stale stored token.

```bash
# 1. confirm the key is accepted (exit code 1 is SUCCESS here — GitHub gives no shell)
ssh -T git@github.com

# 2. clone over SSH
cd ~
git clone git@github.com:Kaiz3n-ios/your-ai-radar.git
cd your-ai-radar

# 3. already have a clone pointing at HTTPS? just switch the remote:
git remote set-url origin git@github.com:Kaiz3n-ios/your-ai-radar.git
git remote -v      # should show git@github.com:...
```

`./fix_git_auth.sh` only helps HTTPS users — if you're on SSH you don't need it at all.

### Checking which release you have

```bash
SUITE="/home/Dav3/Downloads/ai-telegram-growth-suite (6)/ai-telegram-growth-suite"
cat "$SUITE/VERSION" 2>/dev/null || echo "OLDER THAN 1.4.0 — re-download the zip"
grep -q -- "--digest" "$SUITE/cloud_runner.py" && echo "phase 2 present" || echo "phase 2 MISSING"
```

`No such file or directory` when running any helper script simply means your unzipped copy predates
that script. Re-download `ai-telegram-growth-suite.zip`, unzip, and point `SUITE` at the new folder —
don't reuse the `(6)` one.

---

## §17. Gemini: your key is fine, the model name was dead

You set `LLM_PROVIDER=gemini` + `GEMINI_API_KEY`. Both were needed — but the code asked for
**`gemini-2.0-flash`, which Google shut down on 2026-06-01.** Your key was never the problem; the
request would have failed every single time and every post would have quietly fallen back to the raw
GitHub description. Fixed in **1.5.0**.

### What changed

| Was | Now |
|---|---|
| one hardcoded model `gemini-2.0-flash` (dead) | fallback chain: `gemini-3.5-flash-lite` → `gemini-3.8-flash` → `gemini-flash-latest` → `gemini-2.5-flash-lite` |
| key in the URL (`?key=…`) | key in an `x-goog-api-key` header — httpx error messages quote the full URL, so the old form could have written your key into the Actions log |
| any failure = one vague line | actionable mapping: `API_KEY_INVALID` → wrong/revoked key · `429` → daily quota · `404` → model retired, try next · `5xx` → temporary |
| `maxOutputTokens: 200` | `512`, so newer "thinking" models can't burn the whole budget and return empty text |
| parsed `parts[0]` blindly | joins all text parts, and treats an empty answer as a failure and tries the next model |

Model strings rot on a schedule — the 2.5 family was rerouted on **2026-12-01**, nine days ago. This
is why the name is now a list, not a constant.

### Prove it in 15 seconds (no key handling, posts nothing)

**Actions → LLM Key Check → Run workflow.** It runs inside GitHub using your stored secret:

```
[test-llm] provider = gemini
[test-llm] GEMINI_API_KEY = AIzaSy…7890 (39 chars)
[test-llm] model chain = gemini-3.5-flash-lite, gemini-3.8-flash, gemini-flash-latest, gemini-2.5-flash-lite
[llm] gemini-3.5-flash-lite: ok
[test-llm] ✅ working
[test-llm]   summary : Fine-tunes LLMs 2x faster using 70% less VRAM...
[test-llm]   who_for : devs training LLMs on a single GPU
```

Diagnosed with a deliberately invalid key on our side, so the failure path is verified too:

```
[llm] gemini-3.5-flash-lite: HTTP 400 — key rejected — wrong key, or it was revoked
[test-llm] ❌ no summary produced
```

Or locally, if you have the key handy:

```bash
LLM_PROVIDER=gemini GEMINI_API_KEY='AIza…' python3 cloud_runner.py --test-llm
```

### Failure modes, translated

| Output | Meaning | Fix |
|---|---|---|
| `API_KEY_INVALID` on all models | key wrong / revoked / truncated | regenerate at aistudio.google.com/apikey |
| `429 RESOURCE_EXHAUSTED` | free-tier requests-per-day used up | posts keep publishing without summaries; shorten chain or raise quota |
| `403 PERMISSION_DENIED` | Generative Language API not enabled for the key's project | enable it in Google Cloud console for that project |
| `404` then success | old model retired | nothing — the chain moved on |

**A broken LLM never blocks a post.** Verified: with a bad key the run still produced a full post
using the GitHub description. Summaries are an upgrade, not a dependency.

---

## §18. Plain-language summaries (your prompt change)

Your instinct was right: `"An agentic self-modifying code synthesis pipeline for symbolic Lisp
workloads"` is a sentence only its author can love. `"An AI that edits its own code to get better.
Built in Lisp."` is a sentence that makes someone click. **1.6.0** bakes your rule into the prompt.

### The rule now sent to Gemini

```
SUMMARY RULE — explain it in one or two sentences a smart 12-year-old could understand.
Lead with what the user can DO with it, not how it is built.
Banned unless unavoidable: LLM, inference, transformer, gradient, embedding, quantized,
fine-tune, RAG, vector, agentic, orchestration, framework, pipeline.
No hype, no emoji, no markdown, no code.
Good: "An AI that edits its own code to get better. Built in Lisp."
Bad:  "An agentic self-modifying inference pipeline for symbolic Lisp workloads."

WHO_FOR RULE — one short human phrase, starting with a role or situation,
e.g. 'devs whose laptop can't run big models', 'students learning Rust'.
```

Few-shot beats instruction: the Good/Bad pair is what actually moves the output.

### Two safety nets, because models drift back to jargon

1. **Markdown/quote stripping** — it still wraps values in `**` or `"…"` sometimes. Cleaned.
2. **Jargon detector** — if a banned word survives, the line is kept but logged:
   `[llm] summary still jargon-y, keeping it but flagging: …` so you can spot it in Actions.

9 parser tests in `tests/test_llm_parse.py` (all passing):

```bash
python3 tests/test_llm_parse.py     # exit 0 = good
```

### Tuning the bar

`MIN_STARS=300` let a 787-star repo through — intentional while the channel is small, because
interesting-but-obscure beats famous-but-known. Raise it when you want only headline repos:

```yaml
MIN_STARS: "1000"    # .github/workflows/auto_radar.yml
```

---

## §19. `git push` rejected — why, and the permanent fix

```
! [rejected]  main -> main (fetch first)
```

Not a broken repo, not auth. **The Actions bot commits to `main` on every run**
(`chore(state): update seen repos + post history`), so the remote moved while you were working.
Your commit stayed local and safe.

### One-time fix

```bash
cd ~/your-ai-radar
git pull --no-rebase --no-edit origin main
git push
```

Only if it reports a conflict in `data/*.json` (you'd have to have committed state files):

```bash
git checkout --theirs -- data/     # in a MERGE, --theirs = the remote = correct
git add data/ && git commit --no-edit && git push
```

`--theirs` and `--ours` **invert inside a rebase** — that's the trap. Prefer a merge when resolving
by hand.

### Permanent fix — `push_update.sh`

```bash
./push_update.sh "$HOME/Downloads/ai-telegram-growth-suite-1.6.1"
```

fetch → rebase your work onto the bot's state commit → sync files → preflight → parser tests →
commit → push → auto-retry if the bot lands another commit mid-flight.

Conflicts on `data/*.json` are resolved automatically in favour of GitHub's copy (it's machine
state; the newest wins). A conflict in a real source file stops the script instead of guessing.

Rehearsed against real git repos:

| Scenario | Result |
|---|---|
| local commit pending, bot pushed meanwhile | rebased, pushed, bot state preserved |
| both sides edited `data/seen_cloud.json` | auto-resolved, remote kept `BOT-WINS` |
| nothing to do | exits clean, no empty commit |
| wrong branch name | tells you the remote's default branch, doesn't blame SSH |
| real SSH failure | separate message with `ssh-keygen` guidance |

The workflow's own push now also rebases and retries, so the bot can't lose state to a race either.

---

## §20. No scheduled run, then a duplicate post — two different failures

### Root cause A: the schedule never fires (manual works)

A `schedule:` trigger **only runs from the repository's default branch.** Manual
`workflow_dispatch` runs from whatever branch you pick — which is exactly why manual worked and
the clock never did. Check it:

```bash
cd ~/your-ai-radar
git remote show origin | grep "HEAD branch"      # must print: HEAD branch: main
git show origin/main:.github/workflows/auto_radar.yml | grep -A3 "schedule:"
```

If `HEAD branch` says **master** while your workflow lives on **main**, that is the whole bug.
Fix in the browser: **Settings → Branches → Default branch → main**, or switch the local branch:
`git branch -m main` then push.

Three other things that stop the clock, in order of likelihood:

| Check | Where | Fix |
|---|---|---|
| `This workflow is disabled` banner | Actions → the workflow page | click **Enable workflow** |
| Actions off for the repo | Settings → Actions → General | **Allow all actions** |
| Workflow permissions = read-only | Settings → Actions → General → Workflow permissions | set **Read and write** (read-only silently breaks every state push) |

After the corrected file lands on the default branch, GitHub registers the cron within about an
hour. Nothing to click.

### Root cause B: the duplicate post

`data/seen_cloud.json` is your dedupe file, and it is only updated if the **last step** of the run
succeeds. A rejected `git push` there means the dedupe file never moves — so the next run sees
today's repo as new and posts it again. Three fixes in 1.7.0:

| Fix | What it does |
|---|---|
| `if: always()` on the save step (your suggestion) | state is committed even when the post step exploded |
| `try/finally` in `cloud_runner.py` | same guarantee inside Python: a mid-run `400` still saves the posts that did succeed, and prints `::warning::` when nothing was published |
| **dedupe recovered from `history_cloud.json`** | even if the state commit fails again, any repo posted in the last 14 days is skipped. Prints `[dedupe] recovered N key(s) from history — seen file was stale` |
| `concurrency: ai-radar-publish` | a manual run and a scheduled run can no longer race and both post the same repo |

Verified: stale seen file + one history entry → the repo was skipped and a *different* repo posted.
Simulated Telegram `400` mid-run → state still written, warning emitted, exit 0.

### Root cause C (your second suggestion, adopted)

`17 4,10,16 * * *` instead of `0 4,10,16 * * *`. Every workflow on GitHub that wants "the top of
the hour" queues at the same second; `:17` misses that herd, so the run starts closer to on time.
Digest moved to `23 17 * * 0`. New posting times: **07:17 / 13:17 / 19:17 EAT**.

### Escape hatch

```bash
python3 cloud_runner.py --allow-repeat --dry-run     # ignore dedupe on purpose
```

---

## §21. The .deb and init systems — SysVinit *or* runit, never systemd

**Short answer: you run neither, because you don't need the .deb for what's live now.** Engine 1 runs
in GitHub Actions, Engine 2 runs on Cloudflare. The `.deb` is only for **local** use: Engine 3
(MTProto keyword listener), `airadar doctor`, and running the bot on the laptop by hand.

**Second short answer: if you do install it, it works under both.** No systemd anywhere. As of
1.8.0 the package ships real init integration and a single `airadar` command that detects which one
your boot uses.

### What it installs

| Path | What it is |
|---|---|
| `/usr/bin/airadar` | the only command you need — start/stop/status/logs/doctor |
| `/etc/init.d/airadar` | SysVinit service (antiX and Debian default) |
| `/etc/sv/airadar/run` + `finish` | runit service, 5 s backoff so a crash loop can't spin the CPU |
| `/etc/sv/airadar/log/run` | `svlogd` logging into `/var/log/airadar/` |
| `/etc/default/airadar` | `AIRADAR_HOME`, `AIRADAR_USER`, `AIRADAR_ARGS` |

`postinst` registers with `update-rc.d` **and** links `/etc/sv/airadar` into whichever runit service
directory exists (`/etc/service`, `/var/service`, or `/etc/runit/runsvdir/default`). It never starts
anything on its own.

### Which am I on?

```bash
airadar status
```
→ `init system: sysv` or `init system: runit` (or `none` if you run it from a folder without
installing). That single line decides which commands below apply.

### AntiX / Debian with SysVinit

```bash
sudo dpkg -i ai-telegram-growth-suite_1.8.0_all.deb
cd /opt/ai-telegram-growth-suite
sudo ./setup_antix.sh        # creates .venv
sudo ./set_secrets.sh        # paste a LIVE bot token (hidden input)
airadar doctor               # must end: doctor: all checks passed
sudo airadar start
sudo service airadar status  # or: /etc/init.d/airadar status
```
Survives reboot via the `2 3 4 5` runlevels. Logs: `/var/log/airadar.log`.

### AntiX booted with runit

```bash
sudo dpkg -i ai-telegram-growth-suite_1.8.0_all.deb
airadar status               # → init system: runit
sudo sv up airadar
sudo sv status airadar       # → run: airadar: (pid 1234) 3s
sudo sv down airadar
sudo tail -f /var/log/airadar/current
```
If `postinst` says it could not find a service directory, link it yourself:
`sudo ln -s /etc/sv/airadar /etc/service/airadar`.

### Why the pairing works

SysVinit and runit both just need a script that runs in the foreground — the init script daemonises
`main.py` with a pidfile, and runit's `run` script `exec`s it and supervises the exit. No `.service`
units, no `systemctl`, no dbus. `airadar` chooses at runtime, so the same package is correct on a
laptop that dual-boots SysVinit and runit.

### Verified, not assumed

| Test | Result |
|---|---|
| every shipped script `bash -n` / `sh -n` | pass |
| SysVinit start → status → stop against a stub app | pid tracked, log written, clean stop, `status` exit 0 then 3 |
| runit `run` script | execs the app, stays in foreground (killed by timeout = correct) |
| `airadar doctor` on a fake install | detects missing venv, reports token shape `123456…t_00 (43 chars)` |
| truncated token `123456789:AAH` | `BOT_TOKEN: too short (13 chars) — truncated paste?` |
| start with no `.env` | refuses with exit 6 instead of crash-looping |
| payload | 0 `__pycache__` entries, no `.env` |

---

## §22. "tests FAILED — not pushing" with no httpx installed

```
ModuleNotFoundError: No module named 'httpx'
❌ tests FAILED — not pushing
```

Correct behaviour, wrong test. The parser test imported `cloud_runner.py`, which imports `httpx`
at the top — so a laptop that has not run `setup_antix.sh` could not run a test about JSON parsing.
Fixed in **1.8.1**:

| Change | Effect |
|---|---|
| `modules/llm_reply.py` | the parser moved into a **stdlib-only** module (`re`, `json`) |
| test imports that module only | passes on a machine with zero third-party packages |
| `push_update.sh` prefers `./.venv/bin/python` | uses your venv when one exists |
| `push_update.sh` treats `ModuleNotFoundError` as environment, not failure | prints the fix and continues instead of stranding a good release |

Proof: the suite was run with `httpx`, `bs4`, `telethon`, `aiosqlite` and `dotenv` all blocked on
`PYTHONPATH` — 9/9 parser tests still pass.

Install the deps once, properly:

```bash
cd /opt/ai-telegram-growth-suite     # or wherever the suite lives
sudo ./setup_antix.sh                # creates .venv and installs requirements
# or, without a venv:
python3 -m pip install --user -r requirements.txt
```

### If `push_update.sh` stops before committing

It exits **before** `git commit`, so the freshly synced files are sitting in your working tree
uncommitted. That is recoverable with three commands:

```bash
git status --short                # shows the synced files
git add -A
git commit -m "chore: suite <version>"
git push
```

---

## §23. Why dedupe never worked: `.gitignore` was eating the state

```
$ git show HEAD:data/seen_cloud.json
fatal: path 'data/seen_cloud.json' does not exist in 'HEAD'
```

That line is the whole story. `.gitignore` contained:

```
data/            ← ignores the DIRECTORY
data/seen_cloud.json
```

**Git cannot re-include a file whose parent directory is excluded.** So in every run since day one:

1. `git add data/seen_cloud.json` → `The following paths are ignored`
2. the `|| true` on that line swallowed the error
3. `git diff --staged --quiet` was therefore true → `no state change to commit`
4. the step exited **green**, and the dedupe file was never committed

Green logs, zero persistence. That is why a manual run reposted the same repo, and why the
history-recovery fix could not help: history was never committed either.

### The fix (1.8.2)

```diff
-data/
-data/seen_cloud.json
+# ignore data/* NOT data/ — git cannot re-include inside an excluded directory
+data/*
+!data/seen_cloud.json
+!data/history_cloud.json
```

Plus the workflow now refuses to fail silently:

```yaml
mkdir -p data
git add -f data/seen_cloud.json data/history_cloud.json
if [ -z "$(git ls-files data/)" ]; then
  echo "::error::dedupe state is not tracked by git — check .gitignore"
  exit 1
fi
```

Verified in a real repo: `git check-ignore` shows `data/sub/junk.txt` still ignored while both state
files stage cleanly, and the simulated save step produced:

```
[master 6b9e716] chore(state): update seen repos + post history
 create mode 100644 data/history_cloud.json
 create mode 100644 data/seen_cloud.json
```

### Consequence to expect

Your `data/` directory starts empty, so **the next run posts a repo you may already have shown**
(separate from the one you ran manually — nothing remembers it). From that run onward, dedupe is real.
The Sunday digest also needs ≥2 posts in the last 7 days before it will publish, and it now says
*"the N biggest free AI tools we posted this week"* instead of claiming view counts we cannot measure.

---

## §24. Style harvesting — learning from public channels, for $0

Apify's free tier works (no card, $5/month, blocks instead of billing) but it is the wrong tool:
Instagram/TikTok are video-first, and X's free tier is capped at **5 runs × 10 items with no API
access**. Meanwhile `t.me/s/<channel>` returns **post text with view counts**, no key, no account.

### Your three channels

| Channel | Result |
|---|---|
| `bestaitoolsai` | **22.6K subs** · 17 readable posts · median **2,990 views** |
| `Best_AI_tools` | **165K subs** · 5 readable posts · median **5,870 views** |
| `BFMcfkxpQ9M0MWZk` | **HTTP 302 — invite link, no public preview.** Unreadable without joining; that one needs Engine 3 (MTProto), not HTTP |

### The bug this was built to avoid

The two newest posts on `bestaitoolsai` read **158 and 34 views** against a 2,990 median — because
they were published minutes ago. Ranking by raw views would have taught us to write like the
34-view post. So **posts younger than 48 h are excluded** and the exclusion is reported:

```
[style] @bestaitoolsai: 17 posts · median 2990 views   (3 post(s) younger than 48h excluded)
```

### What it learned from your niche, today

```
top 5 of 22 posts: opening line 47.6 chars · whole post 748 chars
                   20% open with an emoji · 40% put a number in the opening line · 0% contain a link
```

Read that last one again: **0% of top performers put a link in the body.** Yours does — the repo URL
sits in the text. Moving it into the button is the single cheapest change on the table.

### How it feeds the posts

The brief is appended to the LLM system prompt (verified: with a brief the prompt contains it *and*
still contains the 12-year-old rule; without one it is byte-identical to before):

```
STYLE — posts that performed best in this niche recently looked like this
(opening lines only, do not copy the wording):
  · "Let AI build editable 3D models using Python. 🧊"
  · "Prompt for Website Conversion"
  · "A collection of highly polished AI animations 🎬"
Averages for the top 5 posts: opening line 47.6 chars, whole post 748.0 chars…
Match that shape. Keep the meaning accurate.
```

Structure only — URLs and @mentions are stripped, text is never republished.

### Controls

```bash
# see what it currently thinks, posting nothing
STYLE_CHANNELS=bestaitoolsai,Best_AI_tools python3 cloud_runner.py --harvest --dry-run

# turn it off entirely
STYLE_CHANNELS= python3 cloud_runner.py --dry-run
```

In the workflow it defaults to `bestaitoolsai,Best_AI_tools` and can be overridden by a repo
variable `STYLE_CHANNELS` (Settings → Secrets and variables → Actions → Variables). Fetching is
cached for 24 h, and any failure falls back to cached data — a network hiccup never blocks a post.

### Tests

`tests/test_style_harvest.py` — 22 offline assertions against two saved HTML fixtures: view parsing
(`3.12K`), subscriber parsing, HTML stripping, the 48 h recency guard, top-quartile selection,
feature fingerprints, and that the brief contains no URLs.

---

## §25. Freshness — a January repo cannot be announced in December

You were right to push on this. The search source had **no creation filter** at all:

```
?q=(llm+OR+ai-agent+OR+mcp+OR+rag+OR+local-ai)+stars:>80&sort=updated
```

`sort=updated` means "a commit landed recently", not "this is new". Real output from that query:

| created | age | repo |
|---|---|---|
| 2025-06-16 | **542 days** | ROCm/FastFlowLM |
| 2025-06-16 | **497 days** | strands-agents/evals |
| 2026-04-14 | 240 days | morluto/rea |

Announcing any of those as a fresh find in December would be a lie your readers could check in one
click.

### Two layers, because one is not enough

**Layer 1 — the query only sees recent repos**

```
created:>2026-08-12  +  sort=stars
```

| window | candidates returned | their ages |
|---|---|---|
| 120 days | 5 | 8, 46, 63, 64, 107 |
| 30 days | 5 | 8, 15, 19, 21, 24 |

Hacker News got the same treatment: `created_at_i>` is now part of the request, so "Show HN" means
*this week's* Show HN, not a 2019 thread with 400 points.

**Layer 2 — the gate, in case something slips through**

```
[skip] ccch1mneyyy/dsh-Go: created 2026-10-25 (46d old > 10)
[skip] jub0t/Concat: created 2026-08-25 (107d old > 10)
[posted] wrong-nebula/sculta · created 8d ago
```

Every post now prints the age of what it published, so the claim is auditable in the log.

### The honest exception: Trending

`github_trending` items are **exempt** from the age gate, deliberately. A 4-year-old repo can be
trending today, and the header says "TRENDING", which is true. It never says "new". Search and HN
posts imply novelty, so they are gated.

### And the same rule for style

Learned formats rot too. Style harvesting now keeps posts **48 h – 45 days** old: young enough for
the view count to mean something, recent enough that the format is current. The note says which
bound did the excluding:

```
excluded: 3 younger than 48h, 2 older than 45d
```

### Dials

| Env var | Default | Meaning |
|---|---|---|
| `MAX_REPO_AGE_DAYS` | 120 | oldest a repo may be and still be announced as new |
| `STYLE_CHANNELS` | off | public channels to learn structure from |
| `STYLE_MAX_AGE_HOURS` | 24 | how often the style data is re-fetched |

Tests: `tests/test_freshness.py` — 17 assertions covering both bounds of the gate, the Trending
exemption, the HN window (asserted on the real request URL), and the style age window.

---

## §26. The scheduler that actually fires: Cloudflare cron → GitHub dispatch

Three attempts, no scheduled run. GitHub's `schedule:` has never fired for this repo, and even when
it works it drifts 5–20 minutes. So stop waiting for it: **your Worker now has a cron trigger** and
dispatches the workflow through the API.

```
Cloudflare cron (04:17 / 10:17 / 16:17 UTC)
   → POST /repos/{repo}/actions/workflows/auto_radar.yml/dispatches
      → GitHub runs the workflow immediately
```

Cloudflare gives every account **5 cron triggers free, no card** — the same Worker that runs your
referral bot. Nothing new to sign up for.

### Deploy, in this order (order matters)

**1. Push the suite first** — the workflow now declares a `mode` input:

```bash
cd ~/Downloads && unzip -o ai-telegram-growth-suite_1.10.0.zip
SUITE="$HOME/Downloads/ai-telegram-growth-suite-1.10.0"
cd ~/your-ai-radar && "$SUITE/push_update.sh" "$SUITE"
```

**2. Make a fine-grained PAT** (free, no card): github.com/settings/personal-access-tokens/new
- Repository access → **Only select repositories** → `your-ai-radar`
- Permissions → **Actions: Read and write** · **Contents: Read**
- Expiry: 90 days (diary it — an expired PAT silently stops the schedule)

**3. Worker → Settings → Variables and Secrets**

| Name | Type | Value |
|---|---|---|
| `GITHUB_DISPATCH_REPO` | Text | `Kaiz3n-ios/your-ai-radar` |
| `GITHUB_WORKFLOW_FILE` | Text | `auto_radar.yml` |
| `GITHUB_REF` | Text | `main` |
| `AIRADAR_CRON_ENABLED` | Text | `true` |
| `GITHUB_DISPATCH_TOKEN` | **Secret** | the `github_pat_…` string |
| `GITHUB_DIGEST_CRON` | Text *(optional)* | `23 17 * * 0` |

**4. Paste the new `worker.js`** (135.7 KB) in the dashboard editor, Deploy.

**5. Worker → Settings →Trigger Events → Cron Triggers → Add**

```
17 4,10,16 * * *      ← 07:17 / 13:17 / 19:17 EAT, daily posts
23 17 * * 0           ← Sunday 20:23 EAT, weekly digest
```

### Prove it in three calls

```bash
W=https://<your-worker-subdomain>.workers.dev

curl -s $W/version                       # must show build 1.3.0
curl -s $W/cron-selftest                 # ok:true, token:"set", fires:"enabled"
curl -s "$W/cron-run?key=YOUR_WEBHOOK_SECRET"   # ok:true → a workflow run starts in ~10s
```

`/cron-selftest` never fires anything. `/cron-run` needs your `WEBHOOK_SECRET`, fires exactly one run,
and maps failures to a fix: `401` expired PAT · `403` needs Actions: write · `404` repo not visible to
the token · `422` wrong ref.

### Why two schedulers cannot double-post

`MIN_MINUTES_BETWEEN_POSTS=90` (new): if the last post in history is younger than 90 minutes, the run
exits immediately with `[guard] last post was 10 min ago (< 90) — skipping`. So leaving GitHub's
`schedule:` block in place as a backup is safe — worst case is one ignored run, never two posts.

### The digest bug this uncovered

`workflow_dispatch` carries **no `github.event.schedule`**, so under the dispatcher the digest step
could never have matched its condition — and worse, the *daily* step's `!=` would have been true every
Sunday. Fixed both ways:

```yaml
on:
  workflow_dispatch:
    inputs:
      mode: { type: choice, options: [auto, digest], default: auto }

- name: Post weekly digest
  if: github.event.schedule == '23 17 * * 0' || github.event.inputs.mode == 'digest'
- name: Scrape & publish
  if: github.event.schedule != '23 17 * * 0' && github.event.inputs.mode != 'digest'
```

The Worker only sends `inputs` for the digest cron, so the daily dispatch stays byte-identical to
before — a workflow without declared inputs rejects any payload carrying them (HTTP 422).

Verified with mocked fetch: daily payload `{"ref":"main"}`, digest payload
`{"ref":"main","inputs":{"mode":"digest"}}`, missing token makes **zero** network calls,
`AIRADAR_CRON_ENABLED=false` disables it, `/cron-run` without the key returns 401.

---

## §27. The A–Z stress test (1.10.10) — 24 real bugs found and fixed

Before deploying anything, every Python module, the Worker, the shell scripts and the
packaging were put under a written test harness. **Round 1 (§27) found 13 bugs; round 2
(§27.1) found 9 more.** Nothing below is theoretical: each bug was
reproduced by a failing assertion first, then fixed, then the assertion turned green.

### How to run the whole audit yourself

```bash
cd ai-telegram-growth-suite
python3 tests/stress_python.py            # 127 checks — parsers, freshness, LLM, formatting
python3 tests/stress_extras.py            # 239 checks — SQLite, config, vault, workflow, shell
node    tests/stress_worker.mjs           # 89 checks  — routes, auth, cron, referral engine
python3 tests/test_build_consistency.py   # 75 checks  — versions, packages, secrets, docs
python3 tests/test_llm_parse.py tests/test_style_harvest.py tests/test_freshness.py
```

Everything is offline. No token, no network, no channel, no cost.

### Bugs found in the Worker (`worker.core.js`)

| # | Bug | What it did in production | Fix |
|---|-----|---------------------------|-----|
| 1 | `JSON.parse("null")` succeeded, then `update.message` threw | A single malformed delivery returned 500 | Reject any non-object body with 200 |
| 2 | Error boundary returned `500 worker error: <err.message>` | Telegram **re-delivers** a 5xx forever — one blocked user became an endless retry storm | Log the error, answer `200` |
| 3 | `err.message` was echoed to the caller | A failed `fetch` puts the **bot-token URL** in the message | Never echo it; return a fixed string |
| 4 | `tgApi()` did not catch a network-level throw | DNS/TLS blip aborted `/start` with **no reply at all** | Return `{ok:false, description}` like a normal API error |
| 5 | A non-object value in KV was trusted | `userData.first_name = …` on a string threw → that user's **every** command 500'd forever | Validate the shape, rebuild the record if it is junk |
| 6 | `BUILD` was hard-coded `1.3.0` | `/health` and `/version` would have said **1.3.0** on a 1.10.x deploy | `build_worker.py` now stamps `BUILD` from `VERSION`, in both files |

### Bugs found in Python

| # | Bug | Effect | Fix |
|---|-----|--------|-----|
| 7 | `_stars_to_int` stripped non-digits | `"12.5k"` → **125**, `"1.2K"` → **12**, `"3M"` → **3** → silently failed the 300-star gate | k/M/B regex + multiplier |
| 8 | Post body was unbounded | A 20 000-char description guaranteed a Telegram **400** (>4096) | Truncate body to 700 chars + `…` |
| 9 | `recent_history_keys` assumed dicts | One int in the history file → `AttributeError`, no post that run | `isinstance(entry, dict)` |
| 10 | `load_seen` accepted any JSON | A dict yielded its *keys* as "seen" repos; a string yielded characters → nothing ever posted again | List check + per-item `str` check |

### Bugs found in the build/packaging

| # | Bug | Effect | Fix |
|---|-----|--------|-----|
| 11 | `/etc/default/airadar` was not a `conffiles` entry | Your edits were silently overwritten on upgrade | `DEBIAN/conffiles` lists it and the init script |
| 12 | With `AIRADAR_USER` set, `su … echo $! > /run/airadar.pid` could not write | `airadar start` reported "failed to start" while the bot was running | `start-stop-daemon --chuid --make-pidfile`, with a fallback |
| 13 | `build_deb.sh /new/dir` failed with a raw `dpkg-deb` error; staging dir leaked | Confusing failure + a full suite copy left in `/tmp` per build | `mkdir -p "$OUT"`, `trap … EXIT` cleanup, VERSION guard |

Also: `main.py --help` used to start the bot and die with `TelegramUnauthorizedError`;
it now prints usage before loading `.env` or touching the network.
And `build_zip.sh` is new — the release zip is now reproducible instead of hand-staged.

### The verification story

The worker harness originally authenticated with `?secret=…`, but the webhook authenticates
with the `X-Telegram-Bot-Api-Secret-Token` **header**. Every "malformed update doesn't crash"
test was therefore passing on a 403 it never reached. That is exactly the class of false green
this audit existed to kill — the harness now asserts the *handled* status, not just "not 500".

### §27.1 Round 2 — the surface round 1 only syntax-checked

Round 1 covered the radar pipeline and the Worker. Round 2 went after the SQLite layer,
the aiogram bot helpers, config, the Vault HTML, the workflow's shell body, the 11 shell
scripts, requirements pinning, and the real entry points. **9 more bugs found, all fixed.**

| # | Area | Bug | What it did | Fix |
|---|------|-----|-------------|-----|
| 14 | `modules/database.py` | A join from a referrer who is not in `users` still inserted the `referral_joins` row | `invited_user_id` is UNIQUE, so that invited user was **permanently uncountable** for every real referrer (SQLite does not enforce the FK by default). Silent lost referrals. | Check the referrer exists before burning the slot |
| 15 | `config.py` | `int(os.getenv(...))` evaluated while the class body ran | One typo (`SCAN_INTERVAL_HOURS=4h`) raised `ValueError` at import — bricking `main.py`, `cloud_runner.py` **and the whole GitHub Action** | `_int_env()` falls back and prints a warning |
| 16 | `.github/workflows/auto_radar.yml` | Save-state step ran `git add -f data/seen_cloud.json` with no such file on the very first run | `git add` on a missing pathspec exits non-zero → **red build after a successful post** | Create the files with `[]` first |
| 17 | `modules/channel_resolver.py` | Junk input was blindly prefixed with `@` | `https://t.me/` became `@https://t.me/`, `-` became `@-`, then failed deep inside `getChat` with a baffling error | Validate against the username shape, else return `""` |
| 18 | `cloud_runner.load_history()` | Trusted every entry in the history file | A stray int/str would blow up `build_digest()` when it read `h["slug"]` | Drop non-dicts on load |
| 19 | `referral_bot` + `cloud_runner` | `t.me/share/url?url=…` was built without encoding | Telegram invite links contain `+`, which a query string decodes as a **space** — the share button sent friends a broken link. Titles with `&` truncated the share text. | `urllib.parse.quote(…, safe="")` |
| 20 | `test_git.sh` | `bad()` printed ❌ but never failed the exit code | Header promises "Exit 0 = a push will work"; a broken repo or rejected auth still exited 0 | `fail=1` + `exit "$fail"` |
| 21 | `keyword_listener.py` | Returned cleanly when MTProto creds were missing | Exit 0 meant "ran fine" to any supervisor | Returns **2** |
| 22 | `cloud_runner --dry-run` | Printed `[posted] <repo>` and `posted=1` | A dry run looked exactly like a live post — the same ambiguity behind three "it didn't post" reports | `[dry-run] would post:` and `would_post=` |

Round 2 also proved the pipeline end to end for real: `python3 cloud_runner.py --dry-run`
fetched live GitHub trending, chose a repo, built the post and the buttons, and touched
**no** state file (`ls data/` unchanged).

New harness: `tests/stress_extras.py` — 239 checks, offline.

### §27.2 Round 3 — push mechanics, proven against a real remote

| # | Bug | What it did | Fix |
|---|-----|-------------|-----|
| 23 | `push_update.sh` success banner | Printed `confirm the run used cron 0 4,10,16 * * *` (the workflow says `17 4,10,16`) and promised "Next post lands at 07:00 / 13:00 / 19:00 EAT" from GitHub's own schedule — the schedule that has **never fired** for this repo. Every failed push ended on advice that was wrong twice. | Banner now points at a manual dispatch plus the Worker cron (`/cron-run`), and the consistency test fails if any script mentions a cron other than the one in the workflow. |

`push_update.sh` was executed end to end against a throwaway bare repo before being
documented: pull-with-rebase, sync, preflight, tests, commit, push. The remote ended up with
`VERSION=1.10.3`, both workflows tracked, 55 files, and **no** `.env`, `.venv`, `__pycache__`,
`*.pyc`, `*.db` or `*.session`.

---

## §28. Making GitHub's own cron fire (no Worker needed)

A GitHub `schedule:` fails **silently**. No error, no email, no run — so "no runs" looks
identical to "code is broken". There are only five causes. `.github/workflows/diagnose.yml`
prints which one is yours in a single click.

### Step 1 — push, then run the diagnostic

```bash
cd ~/Downloads && unzip -o ai-telegram-growth-suite_<version>.zip
./push_update.sh "$PWD/ai-telegram-growth-suite-<version>" ~/your-ai-radar "add schedule diagnostic"
```

Then: **Actions → "Diagnose scheduling" → Run workflow** and read section 8 of the log.

### Step 2 — match the log to the cause

| Log says | Cause | Fix |
|---|---|---|
| §2 `DEFAULT BRANCH` ≠ `pushed branch` | You push `main`, the repo's default is `master` (or the reverse). **Schedules only run workflows on the default branch.** | Settings → Branches → switch the default, **or** push the same commit there: `git push origin main:master` |
| §3 lists no `auto_radar.yml` on the default branch | Same cause as above, seen from the file side | Push the file to the default branch |
| §4 `disabled_manually` | The workflow was switched off (button, or an API call) | Actions → the workflow → **Enable workflow** |
| §4 `disabled_inactivity` | 60 days without a commit on the default branch; GitHub disabled it | Push any commit, then **Enable workflow** |
| §5 `{"enabled": false}` or restricted actions | Actions are off for the repo | Settings → Actions → General → **Allow all actions** |
| §2–§5 all fine, §6 shows **no `schedule` event ever** | Private-repo minutes exhausted, or GitHub's scheduler dropped the run | Settings → Billing and plans; then note below |

### The catch nobody documents

The cron is read from the workflow file **on the default branch**, even when you work on
another branch. A perfectly valid `on: schedule` on `main` does nothing while `master` is the
default. That single mismatch explains "the workflow is right there and it never runs".

### After it fires

Open the run and check the **Trigger heartbeat** step — it now prints:

```
triggered by : schedule
cron         : 17 4,10,16 * * *
branch       : main   (default branch: main)
::notice::GitHub's own cron fired: 17 4,10,16 * * *
```

That line is the proof. If it says `triggered by : workflow_dispatch`, something clicked
Run workflow instead of the cron.

### GitHub's scheduler is best-effort — plan for it

GitHub states scheduled runs can be delayed under load and **may be skipped** when the
platform is busy. It is not a cron daemon; it's a hint. That is exactly why the Cloudflare
Worker dispatcher exists (§26): it calls the same workflow through the API, which is a real
request and cannot be silently dropped. Keep both: repo cron first, Worker as the backstop.
Both paths share the same dedupe file, so a run that happens twice still posts once.

---

## §29. Why preflight refused the push (and what it caught)

`preflight.sh` blocked a push with:

```
❌ bot-token-shaped strings found in:
     tests/stress_worker.mjs
```

That was the guard working correctly on **my** file, not yours. The worker stress harness
had a fixture `BOT_TOKEN: '9013261458:AAF-mock-token…only'` — a fake token, but 48
characters of `[A-Za-z0-9_-]` after the colon, which is exactly the shape of a real one.
(Quoting it in full here would trip the same scanner, which is how this was noticed.) It is now shortened to 24 characters: long enough to satisfy the Worker's
own `configIssues()` validator, too short to look like a credential.

Two permanent guards so this cannot happen again:

1. `tests/test_build_consistency.py` now runs **preflight's exact regex** over every file in
   the tree (all extensions — the old scan only looked at `*.py` and the Worker, which is how
   a `.mjs` slipped through) and asserts `preflight.sh` exits 0. Verified by planting a
   token-shaped string and watching the suite go red, then green again.
2. The check runs before every push, because `push_update.sh` calls `preflight.sh`.

### About the real `.env` in the suite folder

It contains a real-shaped token. Checked, not assumed:

- it is **not** in the `.zip` (only `.env.example` is)
- it is **not** in the `.deb`
- it is covered by `.gitignore` line 4, and preflight confirms it is never staged
- and it is **dead**: `getMe` returns `401 Unauthorized`, so it has already been revoked

Nothing to rotate. If you want it gone from your local folder anyway:
`rm .env` — nothing in the suite breaks without it, and `./set_secrets.sh '<fresh token>' '<channel id>'`
recreates it when you deploy.

---

## §30. The repo's own cron has never fired — evidence and the fix path

`Diagnose scheduling` was run on 2026-12-11. Result:

| Check | Evidence | Verdict |
|---|---|---|
| default branch vs pushed branch | `DEFAULT BRANCH : main` / `pushed branch : main` | fine |
| workflow on the default branch | `auto_radar.yml (6193 bytes)` | fine |
| workflow state | `active` for all three | fine |
| cron lines on the default branch | `17 4,10,16 * * *` and `23 17 * * 0` | fine |
| any `schedule` event ever | **11 runs, 11 `workflow_dispatch`, 0 `schedule`** | **the fault** |
| Actions policy | `403 not accessible by integration` | unreadable with the built-in token — **not** a failure |

At least four cron windows passed without a run (Dec 10 10:17 and 16:17 UTC, Dec 11 04:17
and 10:17 UTC). Everything GitHub documents as required is satisfied, so the remaining
question is whether GitHub's scheduler fires for this repository **at all**.

### The probe: let the repo answer in 15 minutes

`.github/workflows/cron_probe.yml` runs every 15 minutes, does nothing but print the time and
the trigger, and **disables itself after the first scheduled fire** so it cannot burn minutes.

- **A `schedule` run appears within ~15-30 min** → GitHub's scheduler works here, and the
  radar cron will fire on the same mechanism. Nothing else to fix.
- **Silent for 60+ min** → the block is repo or account level. Check, in this order:
  1. Settings → Actions → General → **Actions permissions** (must not be "Disable actions")
  2. Settings → Actions → General → **Workflow permissions**
  3. Settings → Billing and plans → **Actions minutes** (a private repo consumes them; a
     exhausted quota stops scheduled runs)
  4. If the repo was ever a **fork**, or was **transferred/renamed**, schedules can stay dead —
     the fix is a fresh commit after the change, sometimes a new workflow file name.

### What each outcome means for the radar

- probe fires → delete `cron_probe.yml`; the radar needs nothing further from the repo side.
  Its runs will show `triggered by : schedule` in the heartbeat step (§28).
- probe silent → keep the Cloudflare Worker dispatcher (§26) as the timer. It calls the same
  workflow through the API, which cannot be silently dropped, and both paths share one dedupe
  file so a double fire still posts once.

`gh workflow disable` needs `actions: write`, which the probe requests for itself; if the
self-disable fails it says so and you can switch it off in the Actions tab.

---

## §31. "stash failed" — what it actually means

`push_update.sh` hides your work in a stash while it pulls, then restores it. If that fails,
**nothing has been changed**: the script stops before touching the remote.

The problem is git's error. Three completely different problems all print
`error: could not write index`, so the old script could only say "stash failed".

| Real cause | What git says | Fix |
|---|---|---|
| Stale `.git/index.lock` (a crashed/killed git) | `error: could not write index` | `rm -f .git/index.lock` |
| Unfinished merge / rebase / cherry-pick | `error: could not write index` | `git rebase --continue` or `git rebase --abort` |
| A file your user cannot read (breaks `stash -u`) | `error: open("x"): Permission denied` | `chmod +r x` |
| git thinks another user owns the clone | `detected dubious ownership` | `git config --global --add safe.directory "<repo>"` |

### Find out which one, in one command

```bash
./git_doctor.sh ~/your-ai-radar
```

Read-only — no stash, no fetch, no commit. It checks, in order: dubious ownership, how many
files are dirty, every `*.lock` under `.git`, unfinished rebase/merge/cherry-pick, files your
user cannot read, whether `.git` is writable, free disk space, and leftover stashes from
earlier runs. Then it prints the exact command that fixes the one thing it found, and exits
non-zero if anything is blocking.

### `push_update.sh` now does this itself

Before stashing it removes a stale lock (only when no git process is running — never while
one is), refuses an unfinished rebase with the right commands instead of a generic failure,
and shows git's real stderr when something else goes wrong. All four cases are covered by
tests in `tests/test_build_consistency.py` §11, each asserting the repo is left untouched.

---

## §32. Recovering a repo stuck mid-rebase (UU files + an autostash)

Symptom: `git status --short` shows lines like

```
UU DO_THIS_NOW.md
UU VERSION
UU cloudflare-worker/worker.core.js
UU cloudflare-worker/worker.js
stash@{0}: On main: push_update autostash 1797005644
```

and every retry of `push_update.sh` says **"stash failed"** — git refuses to stash while a
merge or rebase is unfinished.

### Recovery — 1.10.9 does this for you

A stale rebase whose conflicts are all suite files is now cleared automatically at the start
of `push_update.sh` (before branch detection, because a rebase leaves HEAD detached). It logs
`aborted the stale rebase (nothing lost: you were still at <sha>)` and carries on.

If you are on an older version, or the conflict includes a file the suite does not ship:

```bash
cd ~/your-ai-radar
git rebase --abort || git merge --abort     # undo the half-finished pull
git status --short                          # expect: empty
git stash show --stat stash@{0}             # look before you leap
```

If that stash only holds suite files (VERSION, DO_THIS_NOW.md, worker*.js, tests/…) it has
already been superseded by the zip you are about to install:

```bash
git stash drop stash@{0}
```

If it holds something of yours, `git stash pop` instead after the abort.

### Why it got stuck

`push_update.sh` treated **any** conflict outside `data/` as "needs human judgement". But a
conflict in a file the suite itself ships is meaningless: the very next step copies the suite
over the top, so GitHub's copy was always going to be replaced. The script dead-ended the repo
instead of finishing.

Now:

- conflict in a file the **suite ships** → GitHub's copy is taken, the rebase continues, the
  sync installs the new version (test: divergence on VERSION + `DO_THIS_NOW.md` → push succeeds
  and the pushed VERSION is the suite's)
- conflict in a file the **suite does not ship** (your own notes, `.env`) → still stops, exit 6,
  names the file and prints both `--ours`/`--theirs` commands
- a stale `.git/index.lock` is cleared automatically when no git process is running
- an unfinished rebase is detected **before** any stash attempt and reported with the fix (§31)

If you ever see this again, `./git_doctor.sh ~/your-ai-radar` names the blocker in one command.

### §32.1 The stuck state, cleared automatically

Reported twice in a row: `❌ an unfinished merge/rebase is in the way`. Telling someone to run
`git rebase --abort` and then re-run is a step too many, so 1.10.9 does the abort itself:

- runs **before** branch detection, because a rebase-in-progress leaves `HEAD` detached and the
  old "detached HEAD" guard fired first
- aborts only when **every** unmerged file is one the suite ships — those are replaced by the
  sync seconds later, and the local commits survive, so nothing can be lost
- prints the sha you were on, so it is auditable
- still refuses (exit 5) when the conflict contains a file the suite does not ship, and prints
  the `--ours` / `--theirs` commands for that file

Covered by tests against real repos:

| scenario | expected |
|---|---|
| stuck rebase, suite files only | auto-abort, push succeeds, no rebase left, HEAD back on `main` |
| stuck rebase including `my_notes.txt` | exit 5, file named, rebase left untouched |
| conflict in a non-suite file, no rebase | exit 6, stays unmerged for the human |

### §32.2 "No rebase in progress" but files still show `UU`

This is the state a **quit or killed** rebase leaves, and it is nastier than a normal one:

```
$ git rebase --abort
fatal: No rebase in progress?
$ git merge --abort
fatal: There is no merge to abort (MERGE_HEAD missing).
$ git status --short
UU DO_THIS_NOW.md
UU VERSION
```

There is nothing to abort — the *index* still holds unmerged entries, and every stash or
commit dies with `error: could not write index`. `HEAD` is usually detached too.

**One-line fix, any version:**

```bash
cd ~/your-ai-radar
git checkout HEAD -- <the files git status lists>
git status --short              # expect: empty
git branch --show-current       # empty output = detached; then: git checkout main
```

1.10.10 does it for you: it detects unmerged entries with **no** rebase/merge behind them,
restores those files from `HEAD` (they are suite files, replaced by the sync anyway), then
reattaches a detached `HEAD` to the remote's default branch — after saving the detached commit
as `rescue/detached-<timestamp>` so nothing is ever unreachable.

If any of those conflicted files is one the suite does **not** ship, it stops and prints
`git checkout HEAD -- <file>` for you to decide.

### §32.3 The bug this uncovered: a helper that never existed

`push_update.sh` called `warn "…"` in six places but never defined `warn()`. Under bash without
`set -e` each call died with `warn: command not found` on stderr and execution carried on — so
the recovery steps ran while every explanation of what was happening disappeared. That is why
"it healed my repo but never said so" was possible.

Now: `warn()` is defined, and `tests/stress_extras.py` asserts that **every** shell script
defines every helper it calls (`ok`, `bad`, `warn`, `info`, `step`, `die`) — 13 scripts checked.
