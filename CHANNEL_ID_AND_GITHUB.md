# 🔎 Channel ID & GitHub Upload — The Two Blockers, Solved

Two things stopped you:

1. You could only find **your own user ID**, never the channel's `-100…` id.
2. You expected me to push the project to your GitHub.

Both are handled below — and the good news on #1 is that **you no longer need the numeric ID at all.**

---

## Part 1 — Why you couldn't find the channel ID

`@userinfobot` only ever shows **your personal user ID** (a positive number like `812345678`).
A channel is a *different entity* with its own id that always starts with `-100`.

You can't get it from a bot that doesn't know your channel, and you can't "look it up" in
the Telegram app — it's never displayed in the UI. That's the whole reason it felt impossible.

**Fix: the suite now accepts `@YourChannelUsername` everywhere.** `TARGET_CHANNEL_ID` takes
any of these forms and resolves the numeric id automatically at startup:

```env
TARGET_CHANNEL_ID=@MyAIChannel              # ✅ easiest — public channel
TARGET_CHANNEL_ID=MyAIChannel               # ✅ @ optional
TARGET_CHANNEL_ID=https://t.me/MyAIChannel  # ✅ paste the link
TARGET_CHANNEL_ID=-1001234567890            # ✅ still works if you have it
```

> This is already patched into `config.py`, `modules/referral_bot.py`, `main.py`,
> `cloud_runner.py` **and** `cloudflare-worker/worker.js`. Resolution is cached, so it costs
> exactly one `getChat` call.

Prerequisite: your channel must be **public** (have a username) and your bot must be an
**admin** in it. Settings → Channel → Administrators → Add → your bot →
✅ Post messages + ✅ Invite users via link.

---

## Part 2 — Three ways to get the numeric ID anyway

You may still want the number (for debugging, or for a private channel). Pick one:

### Method A — one command (works because your channel is public)

```bash
cd ~/ai-telegram-growth-suite
python3 get_channel_id.py @MyAIChannel
```

Output:

```
✅ Channel found: My AI Radar
   @username : @MyAIChannel
   Numeric ID: -1002345678901

Paste this into .env:   TARGET_CHANNEL_ID=-1002345678901
```

Add `--write` and it edits `.env` for you:

```bash
python3 get_channel_id.py @MyAIChannel --write
```

### Method B — bubble / private channel (no username)

The Bot API deliberately hides ids of channels you can only reference by forwarding.
So we catch a forwarded post instead:

```bash
python3 get_channel_id.py --listen
```

Then **forward any post from your channel to your bot** in a private chat. The script prints
the hidden `-100…` id and exits.

### Method C — the zero-tool way

1. Add your bot to the channel as **admin**.
2. Post anything in the channel (or just wait for a scheduled post).
3. Open in a browser:
   `https://api.telegram.org/bot<YOUR_TOKEN>/getUpdates`
4. Search the page for `"chat":{"id":-100…` — that's your channel id.

*(If `getUpdates` is empty, the cloud webhook is already set — call
`https://api.telegram.org/bot<TOKEN>/deleteWebhook` first, then check again and re-add
it later with the `/setup-webhook` route.)*

---

## Part 3 — GitHub: you'll push it yourself (2 minutes)

I checked for a GitHub connection in this session and **Arena has no GitHub connector
available** — the app lookup returned `unsupported`. So I can't create the repo or push
files on your behalf, and I'd rather tell you that plainly than pretend otherwise.
Everything below is copy-paste on your antiX machine.

### 3.1 Create the repo (web UI, 20 seconds)

1. <https://github.com/new>
2. Name: `ai-radar`
3. Visibility: **Private** ← important, your `.env`/secrets stay out of public view
   (Actions still get 2,000 free minutes/month on private repos).
4. **Do not** add a README/gitignore — the project already has them.
5. Create repository.

### 3.2 Push from antiX

```bash
sudo apt install -y git          # skip if already installed
cd ~/ai-telegram-growth-suite

git init
git add -A
git commit -m "AI Radar growth suite + free 24/7 cloud setup"

git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/ai-radar.git
git push -u origin main
```

First push asks for credentials — paste a **Personal Access Token** (not your password):

1. <https://github.com/settings/tokens> → *Tokens (classic)* → **Generate new token**
2. Scope: ✅ `repo` → Generate → copy it
3. Username: your GitHub username · Password: **paste the token**

```bash
# so you don't retype it every time
git config --global credential.helper store
```

### 3.3 Verify the workflow actually shipped

```bash
git ls-files .github/workflows/auto_radar.yml
```

That file **must** print a path. If it prints nothing, hidden folders weren't added:

```bash
git add -f .github/workflows/auto_radar.yml
git commit -m "add workflow"
git push
```

> ⚠️ Never `git add .env`. The project ships `.env.example` only; real secrets go into
> **Settings → Secrets and variables → Actions** as described in `DEPLOY_FREE_24_7.md`.

### 3.4 Add the secrets

Repo → **Settings → Secrets and variables → Actions → New repository secret**:

| Name | Value |
|---|---|
| `BOT_TOKEN` | `8123456789:AAH…` |
| `BOT_USERNAME` | `MyAiRadarBot` |
| `TARGET_CHANNEL_ID` | `@MyAIChannel`  ← username is fine now |
| `TARGET_CHANNEL_USERNAME` | `@MyAIChannel` |
| `AFFILIATE_URL` | your affiliate link |
| `AFFILIATE_BUTTON_TEXT` | `⚡ Deploy this repo (free GPU credit)` |

Then **Actions → 24/7 Auto AI Repo Radar → Run workflow**. Green tick = your AI repo is in
the channel. From then on it runs every 4 hours with your PC off.

For Cloudflare, use the *same* `@MyAIChannel` value — the Worker resolves and caches it:

```bash
cd cloudflare-worker
wrangler secret put TARGET_CHANNEL_ID     # paste @MyAIChannel
wrangler deploy
# then open: https://<worker>.workers.dev/setup-webhook?key=YOUR_WEBHOOK_SECRET
# the JSON reply now includes:  "channel": { "ok": true, "numeric_id": "-100…" }
```

That `numeric_id` in the response is your channel id — resolved by the bot, for free. 🙂

---

## Part 4 — Sanity checklist

| Check | Command / place | Expect |
|---|---|---|
| Bot is channel admin | Telegram → Channel → Administrators | bot listed, 2 permissions |
| Username is public | Channel → Edit → Public link | `t.me/MyAIChannel` opens |
| Target resolves | `python3 get_channel_id.py @MyAIChannel` | prints `-100…` |
| Bot token valid | `https://api.telegram.org/bot<TOKEN>/getMe` | `"ok":true` |
| Scraper works | `airadar preview` | prints a formatted post |
| Workflow present | `git ls-files .github/workflows/` | lists the yml |
| Cloud webhook live | `/setup-webhook?key=…` | `"ok": true` |

If `get_chat` fails with **`chat not found`**, the cause is almost always one of: username
typo, channel still private, or the bot was never added to it. Fix those and rerun —
nothing else in the suite needs a numeric id anymore.
