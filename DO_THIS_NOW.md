# ✅ Do This Now — Browser Only, No Terminal

Everything below is clicks in a browser. Your `.env` is already filled and verified,
so there is nothing to type in a terminal at any point.

---

## Your answers first

**1. Is `TARGET_CHANNEL_ID` the channel ID?**
Yes. `-1005976225416` is your channel **"Your Ai Radar"** (`@yourairadar`). Confirmed live via
the Telegram API — it's already set correctly, with `post messages` ✅ and `invite users via link` ✅.

**2. Do all 3 engines run in one repo?**
No — and that's on purpose. Two of them are cloud services that live *outside* the repo:

| Engine | What it does | Where it actually runs | In the repo? |
|---|---|---|---|
| **1. AI repo auto-poster** | scrapes GitHub + Hacker News, posts to channel | **GitHub Actions** (free, every 4h) | ✅ yes — `.github/workflows/auto_radar.yml` |
| **2. Referral + Vault bot** | `/start`, invite links, join tracking, Vault unlock | **Cloudflare Worker** (free, 24/7) | code stored in `cloudflare-worker/`, but you deploy it to Cloudflare |
| **3. Keyword listener** | read-only Telethon scan of niche groups | **your PC** only (needs Telegram login) | code in repo, but it never runs in the cloud |

So: **1 repo + 1 Cloudflare deploy = 24/7 operation with your PC off.** Engine 3 you can skip
entirely until you have a terminal — it's a bonus, not a requirement.

**3. Values already verified for you**

| Setting | Value |
|---|---|
| Channel | `-1005976225416` · `@yourairadar` · "Your Ai Radar" |
| Bot | `@yourairadarbot` |
| Your admin ID | `7641647208` |
| Vault threshold | 3 invites |
| **Webhook secret** (use this) | **`airadar_7f3c9b21e4`** |

---

## Step 1 — Upload the zip to GitHub

File: **`ai-telegram-growth-suite.zip`** (96 KB, in your workspace root next to the `.deb`).
It contains **no `.env`** and no token — I verified that by grepping the archive.

1. Unzip it on your PC. You get a folder `ai-telegram-growth-suite/`.
2. Go to <https://github.com/new>
   * Name: `ai-radar`
   * Visibility: **Public** ← recommended: unlimited Actions minutes + free Pages.
     (Safe: `.env` isn't in the zip, and tokens go into encrypted Secrets, never the code.)
3. On the new repo page click **"uploading an existing file"**.
4. Drag the **contents** of `ai-telegram-growth-suite/` into the box (open the folder first,
   select all files + the `vault`, `modules`, `cloudflare-worker` folders).
5. Commit message: `AI Radar suite` → **Commit changes**.

### The catch with the browser uploader: hidden files

Files starting with `.` are often skipped by drag-and-drop. You need **two** of them, both created
manually in the browser (30 seconds each):

**A. `.gitignore`** → repo → **Add file → Create new file** → name it `.gitignore` → paste:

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

**B. `.github/workflows/auto_radar.yml`** → **Add file → Create new file** → type the whole path
`.github/workflows/auto_radar.yml` (GitHub creates the folders) → paste the file's content from
your unzipped copy (`ai-telegram-growth-suite/.github/workflows/auto_radar.yml`).

> Verify: the repo's file list should now show `.github` and the **Actions** tab should show
> **"24/7 Auto AI Repo Radar"** in the left sidebar.

**C. Do NOT upload your local `.env`.** It isn't in the zip, so just don't add it.

---

## Step 2 — Add the secrets (this is what makes Engine 1 post)

Repo → **Settings** → **Secrets and variables** → **Actions** → **New repository secret**.
Add these five, one at a time (names must match exactly):

| Name | Value |
|---|---|
| `BOT_TOKEN` | your BotFather token (`9013261458:…`) |
| `BOT_USERNAME` | `yourairadarbot` |
| `TARGET_CHANNEL_ID` | `-1005976225416` |
| `TARGET_CHANNEL_USERNAME` | `@yourairadar` |
| `AFFILIATE_BUTTON_TEXT` | `⚡ Deploy AI repos (free GPU credit)` ← edit to your affiliate |
| `AFFILIATE_URL` | your affiliate/product link (or delete these two rows to disable) |

Then: **Actions** tab → if asked, *I understand my workflows, go ahead and enable them* →
click **24/7 Auto AI Repo Radar** → **Run workflow** → **Run workflow** (green button).

~60 seconds later a real AI repo post should appear in **Your Ai Radar**. That's Engine 1 done.

---

## Step 3 — Cloudflare Worker (Engine 2) — do it now

Free plan, **no credit card**. Two browser tabs.

### 3.1 Create the KV store first (the bot needs it)

1. <https://dash.cloudflare.com> → sign up/log in (free).
2. Left sidebar → **Storage & Databases** → **KV** → **Create instance** (or *Create a namespace*).
3. Name: `REFERRAL_KV` → **Add**.

### 3.2 Create the Worker

1. Left sidebar → **Compute (Workers)** → **Create** → **Workers** → **Start with Hello World**.
2. Name: `airadar-referral-bot` → **Deploy**.
3. Click **Edit code**.
4. Delete everything in the editor. Open `cloudflare-worker/worker.js` from your unzipped folder,
   copy **all** of it, paste it in.
5. **Deploy** (top right).

### 3.3 Bind the KV store to the Worker

Worker → **Settings** → **Bindings** (or *Variables* → *Bindings*) → **Add** →
**KV Namespace**:
* Variable name: `REFERRAL_KV`  ← must be exactly this
* KV namespace: `REFERRAL_KV`
* **Save / Deploy**

### 3.4 Add variables (plaintext)

Same **Settings → Variables and Secrets** page → **Add** → type **Text/Variable**:

| Name | Value |
|---|---|
| `TARGET_CHANNEL_ID` | `-1005976225416` |
| `TARGET_CHANNEL_USERNAME` | `@yourairadar` |
| `REQUIRED_INVITES` | `3` |
| `VAULT_REWARD_TITLE` | `The Ultimate Free AI Vault (132 tools)` |
| `VAULT_REWARD_URL` | leave for Step 4 — set once Pages is live |

### 3.5 Add secrets (encrypted)

Same page → **Add** → type **Secret**:

| Name | Value |
|---|---|
| `BOT_TOKEN` | your BotFather token |
| `WEBHOOK_SECRET` | `airadar_7f3c9b21e4` |

**Deploy** again after adding them all.

### 3.6 Turn the bot on (one URL, one click)

Your Worker has a URL like `https://airadar-referral-bot.YOUR-SUBDOMAIN.workers.dev`.
Open this in a new tab, with your own subdomain:

```
https://airadar-referral-bot.YOUR-SUBDOMAIN.workers.dev/setup-webhook?key=airadar_7f3c9b21e4
```

You should see JSON:

```json
{
  "ok": true,
  "webhookUrl": "https://airadar-referral-bot.../webhook",
  "channel": { "ok": true, "numeric_id": "-1005976225416" },
  "telegram_response": { "ok": true, "description": "Webhook was set" }
}
```

`"Webhook was set"` + your channel id = Engine 2 is live 24/7. Instant `/start` replies,
invite-link minting and join tracking now work with your PC off.

> If `channel.ok` is `false`, the `error` field tells you exactly why (usually the bot isn't a
> channel admin, or the id is wrong).

---

## Step 4 — Free Vault page (5 clicks) + point the bot at it

1. Repo → **Settings** → **Pages** → *Source*: **Deploy from a branch** →
   Branch **`main`** / folder **`/ (root)`** → **Save**.
2. Wait ~1 minute → your page is at:

```
https://YOUR-GITHUB-USERNAME.github.io/ai-radar/vault/
```

3. Now set `VAULT_REWARD_URL` to exactly that URL in **both** places:
   * Cloudflare Worker variables (Step 3.4) → **Deploy**
   * GitHub secret `VAULT_REWARD_URL` (Step 2)

That URL is what a user unlocks after 3 friends join.

---

## Step 5 — Prove it works (2 minutes)

**Engine 1:** Actions tab → latest run → green tick → check the channel for the post.

**Engine 2:** in Telegram, from a **second account**:
1. Open `@yourairadarbot` → `/start` → you get your personal invite link + progress bar.
2. Join the channel with that link.
3. Your main account (`7641647208`) receives *"🙌 Someone just joined via your link! 1/3"*.

Make a 3rd join and you get the Vault DM. `/leaderboard` should show the inviter.

---

## Order that avoids re-doing anything

1. Upload repo (+ the 2 manual hidden files)
2. Add the 6 Actions secrets
3. Run the workflow once → first post lands
4. Cloudflare: KV → Worker → paste code → bind KV → vars + secrets → deploy
5. Enable Pages → copy the vault URL
6. Paste that URL into Cloudflare vars **and** the GitHub secret → redeploy Worker
7. Test `/start` from a second account

Do 1–3 first: that alone gives you automated content. Then 4–7 adds the referral engine.
